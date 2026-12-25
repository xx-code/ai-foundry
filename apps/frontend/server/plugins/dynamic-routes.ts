import { withQuery } from 'ufo';
import { getApiBase } from '~/utils/env';
import { API_ROUTES } from '~/shared/routes';
import type { ApiRouteDefinition } from '~/types/shared/routes';

const TOKEN_COOKIE = 'access_token'
const COOKIE_OPTIONS = {
    httpOnly: true,
    secure: !import.meta.dev,
    sameSite: 'lax' as const,
    path:'/'
}

/**
 * Keeps the cookie alive for as long as the token it contains. Using a fixed one-hour
 * maxAge made the browser drop the cookie while the local token (24h) was still valid.
 */
function getTokenMaxAge(token: string): number {
    const fallback = 60 * 60
    const payload = token.split('.')[1]
    if (!payload) return fallback

    try {
        const claims = JSON.parse(Buffer.from(payload, 'base64url').toString('utf8'))
        const expiration = Number(claims.exp)
        if (!Number.isFinite(expiration)) return fallback
        return Math.max(0, Math.floor(expiration - Date.now() / 1000))
    } catch {
        return fallback
    }
}

export default defineNitroPlugin((nitroApp) => {
    const mainApiBase = getApiBase()
    const routes: ApiRouteDefinition[] = Object.values(API_ROUTES).flatMap(group => Object.values(group))

    routes.forEach((config) => {
        nitroApp.router.use(
            config.serverPath,
            defineEventHandler(async (event) => {
                try {
                    const apiBase = mainApiBase
                    let targetPath = config.apiPath

                    const params = getRouterParams(event)
                    const query = getQuery(event)

                    Object.keys(params).forEach((paramKey) => {
                        targetPath = targetPath.replace(`:${paramKey}`, params[`${paramKey}`] as string)
                    })

                    let targetUrl = withQuery(`${apiBase}${targetPath}`, query)
                    const token = getCookie(event, TOKEN_COOKIE)

                    // if (config.session === 'create-oidc') {
                    //     const body = await readBody(event)
                    //     await $fetch.raw(targetUrl, {
                    //         method: 'POST',
                    //         headers: { authorization: `Bearer ${body.token}` }
                    //     })
                    //     setCookie(event, TOKEN_COOKIE, body.token, {
                    //         ...COOKIE_OPTIONS,
                    //         maxAge: getTokenMaxAge(body.token),
                    //     })
                    //     return { ok: true }
                    // }


                    if (config.session === 'create') {
                        const res = await $fetch.raw<{ access_token: string }>(targetUrl, {
                            method: 'POST',
                            body: await readRawBody(event),
                            headers: { 'content-type': getHeader(event, 'content-type') ?? '' },
                        })
                        setCookie(event, TOKEN_COOKIE, res._data!.access_token, {
                            ...COOKIE_OPTIONS,
                            maxAge: getTokenMaxAge(res._data!.access_token),
                        })
                        return { ok: true }
                    }

                    if (config.session === 'destroy') {
                        try {
                            await $fetch(targetUrl, {
                                method: 'GET',
                                headers: token ? { authorization: `Bearer ${token}` } : {},
                            })
                        } finally {
                            deleteCookie(event, TOKEN_COOKIE, COOKIE_OPTIONS)
                        }
                        return sendNoContent(event)
                    }

                    if (targetUrl.includes("health")) {
                        targetUrl = targetUrl.replace("/v2", "")
                    }
                    
                    const result = await proxyRequest(event, targetUrl, {
                        headers: !config.public && token
                            ? { authorization: `Bearer ${token}` }
                            : undefined,
                        // Headers are not sent yet at this point: this is the only place
                        // where deleting the cookie actually reaches the browser.
                        onResponse: (_proxyEvent, response) => {
                            if (response.status === 401) {
                                deleteCookie(event, TOKEN_COOKIE, COOKIE_OPTIONS)
                            }
                        },
                    })

                    return result 
                } catch (err: any) {

                    if (err?.statusCode === 401)
                        deleteCookie(event, TOKEN_COOKIE, COOKIE_OPTIONS)

                    throw createError({
                        statusCode: err?.statusCode || 500,
                        statusMessage: err?.statusMessage || "Backend Request Failed",
                        data: err?.data
                    });
                }
            }),
            config.method.toLowerCase() as any
        )
    })
})
