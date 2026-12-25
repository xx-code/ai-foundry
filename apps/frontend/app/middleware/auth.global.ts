import { useAuth } from "~/composables/auth"

export default defineNuxtRouteMiddleware(async (to) => {
    const { isAuthenticated } = useAuth()
    const isAuth = await isAuthenticated()
    const isLoginPage = to.path === '/login' || to.path === '/register'
    const isCallbackPage = to.path === '/auth/callback'

    if (isAuth && isLoginPage) return navigateTo('/', { replace: true })
    if (!isAuth && !isLoginPage && !isCallbackPage) return navigateTo('/login', { replace: true })
})