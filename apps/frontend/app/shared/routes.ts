import type { ApiRouteDefinition } from '~/types/shared/routes';

export const API_ROUTES = {
    ROOT: {
        WELCOME: {
            serverPath: '/api',
            apiPath: '/',
            method: 'GET'
        },
    },
    AUTH: {
        LOGIN: {
            serverPath: '/api/auth/login',
            apiPath: '/auth/login',
            method: 'POST',
            session: 'create',
            public: true
        },    
        CALLBACK: {
            serverPath: "/api/auth/callback",
            apiPath: "/auth/callback",
            method: "POST",
            public: true,
            session: 'create-oidc'
        },
        LOGOUT: {
            serverPath: '/api/auth/logout',
            apiPath: '/auth/logout',
            method: 'GET',
            session: 'destroy',
        },
        CURRENT_USER: {
            serverPath: '/api/auth/me',
            apiPath: '/auth/me',
            method: 'GET'
        },
        REGISTER: {
            serverPath: '/api/auth/register',
            apiPath: '/auth/register',
            method: 'POST',
            public: true
        }
    },
    USER: {
        GET_USER: {
            serverPath: '/api/users/:user_id',
            apiPath: '/users/:user_id',
            method: 'GET'
        },
        ADD_API_KEY: {
            serverPath: '/api/ai-provider-keys/add-key',
            apiPath: '/ai-provider-keys/add-key',
            method: 'POST'
        },
        GET_API_KEY: {
            serverPath: '/api/ai-provider-keys/:id',
            apiPath: '/ai-provider-keys/:id',
            method: 'GET'
        },
    },
    AI_PROVIDER_KEYS: {
        LIST: {
            serverPath: '/api/ai-provider-keys',
            apiPath: '/ai-provider-keys/',
            method: 'GET'
        },
        ADD: {
            serverPath: '/api/ai-provider-keys/add-key',
            apiPath: '/ai-provider-keys/add-key',
            method: 'POST'
        },
        GET: {
            serverPath: '/api/ai-provider-keys/:id',
            apiPath: '/ai-provider-keys/:id',
            method: 'GET'
        },
        UPDATE: {
            serverPath: '/api/ai-provider-keys/:id',
            apiPath: '/ai-provider-keys/:id',
            method: 'PUT'
        },
        DELETE: {
            serverPath: '/api/ai-provider-keys/:id',
            apiPath: '/ai-provider-keys/:id',
            method: 'DELETE'
        }
    },
    MODEL: {
        PROVIDER_MODELS: {
            serverPath: '/api/models/providers/:provider_id',
            apiPath: '/models/providers/:provider_id',
            method: 'GET'
        },
        GET_ALL_MODELS: {
            serverPath: '/api/models',
            apiPath: '/models/',
            method: 'GET'
        },
        GET_MODEL: {
            serverPath: '/api/models/:id',
            apiPath: '/models/:id',
            method: 'GET'
        },
        DEPLOY_MODEL: {
            serverPath: '/api/models',
            apiPath: '/models/',
            method: 'POST'
        },
        UPDATE_MODEL: {
            serverPath: '/api/models/:id',
            apiPath: '/models/:id',
            method: 'PUT'
        },
        DELETE_MODEL: {
            serverPath: '/api/models/:id',
            apiPath: '/models/:id',
            method: 'DELETE'
        },
        ADD_MODEL_TOOL: {
            serverPath: '/api/models/:id/tool',
            apiPath: '/models/:id/tool',
            method: 'PUT'
        },
        REMOVE_MODEL_TOOL: {
            serverPath: '/api/models/:id/model/:model_tool_id',
            apiPath: '/models/:id/model/:model_tool_id',
            method: 'DELETE'
        }
    },
    MODEL_CHAT: {
        CHAT_ASK: {
            serverPath: '/api/models/:id/chat',
            apiPath: '/models/:id/chat',
            method: 'POST'
        },
        STREAM_CHAT_ASK: {
            serverPath: '/api/models/:id/stream-chat',
            apiPath: '/models/:id/stream-chat',
            method: 'POST'
        }
    },
    USER_MCP_SERVER: {
        LIST_MCP_TOOLS: {
            serverPath: '/api/user-mcp-servers/list-mcp-tools',
            apiPath: '/user-mcp-servers/list-mcp-tools',
            method: 'GET'
        },
        GET_MCP: {
            serverPath: '/api/user-mcp-servers/:mcp_id',
            apiPath: '/user-mcp-servers/:mcp_id',
            method: 'GET'
        },
        GET_MCPS: {
            serverPath: '/api/user-mcp-servers',
            apiPath: '/user-mcp-servers',
            method: 'GET'
        },
        ADD_MCP: {
            serverPath: '/api/user-mcp-servers',
            apiPath: '/user-mcp-servers',
            method: 'POST'
        },
        PUT_MCP: {
            serverPath: '/api/user-mcp-servers/:mcp_id',
            apiPath: '/user-mcp-servers/:mcp_id',
            method: 'PUT'
        },
        DELETE_MCP: {
            serverPath: '/api/user-mcp-servers/:mcp_id',
            apiPath: '/user-mcp-servers/:mcp_id',
            method: 'DELETE'
        }
    },
    AGENT: {
        LIST: {
            serverPath: '/api/agents',
            apiPath: '/agents/',
            method: 'GET'
        },
        CREATE: {
            serverPath: '/api/agents',
            apiPath: '/agents/',
            method: 'POST'
        },
        GET: {
            serverPath: '/api/agents/:id',
            apiPath: '/agents/:id',
            method: 'GET'
        },
        UPDATE: {
            serverPath: '/api/agents/:id',
            apiPath: '/agents/:id',
            method: 'PUT'
        },
        DELETE: {
            serverPath: '/api/agents/:id',
            apiPath: '/agents/:id',
            method: 'DELETE'
        },
        ADD_TOOL: {
            serverPath: '/api/agents/:id/tool',
            apiPath: '/agents/:id/tool',
            method: 'PUT'
        },
        REMOVE_TOOL: {
            serverPath: '/api/agents/:id/tool/:tool_id',
            apiPath: '/agents/:id/tool/:tool_id',
            method: 'DELETE'
        },
        TOOL_FUNCTIONS: {
            serverPath: '/api/agents/:id/tools/:tool_id/functions',
            apiPath: '/agents/:id/tools/:tool_id/functions',
            method: 'GET'
        },
        TEAM: {
            serverPath: '/api/agents/:id/team',
            apiPath: '/agents/:id/team',
            method: 'GET'
        },
        ADD_SUB_AGENT: {
            serverPath: '/api/agents/:id/sub-agents/:sub_agent_id',
            apiPath: '/agents/:id/sub-agents/:sub_agent_id',
            method: 'PUT'
        },
        REMOVE_SUB_AGENT: {
            serverPath: '/api/agents/:id/sub-agents/:sub_agent_id',
            apiPath: '/agents/:id/sub-agents/:sub_agent_id',
            method: 'DELETE'
        },
        PLAYBOOKS: {
            serverPath: '/api/agents/:id/playbooks',
            apiPath: '/agents/:id/playbooks',
            method: 'GET'
        },
        ATTACH_PLAYBOOK: {
            serverPath: '/api/agents/:id/playbook/:playbook_id',
            apiPath: '/agents/:id/playbook/:playbook_id',
            method: 'PUT'
        },
        DETACH_PLAYBOOK: {
            serverPath: '/api/agents/:id/playbook/:playbook_id',
            apiPath: '/agents/:id/playbook/:playbook_id',
            method: 'DELETE'
        },
        RUN: {
            serverPath: '/api/agents/:id/run',
            apiPath: '/agents/:id/run',
            method: 'POST'
        },
        STREAM_RUN: {
            serverPath: '/api/agents/:id/stream-run',
            apiPath: '/agents/:id/stream-run',
            method: 'POST'
        }
    },
    PLAYBOOK: {
        LIST: {
            serverPath: '/api/playbooks',
            apiPath: '/playbooks/',
            method: 'GET'
        },
        CREATE: {
            serverPath: '/api/playbooks',
            apiPath: '/playbooks/',
            method: 'POST'
        },
        GET: {
            serverPath: '/api/playbooks/:id',
            apiPath: '/playbooks/:id',
            method: 'GET'
        },
        UPDATE: {
            serverPath: '/api/playbooks/:id',
            apiPath: '/playbooks/:id',
            method: 'PUT'
        },
        DELETE: {
            serverPath: '/api/playbooks/:id',
            apiPath: '/playbooks/:id',
            method: 'DELETE'
        }
    },
    TASK: {
        LIST: {
            serverPath: '/api/tasks',
            apiPath: '/tasks/',
            method: 'GET'
        },
        CREATE: {
            serverPath: '/api/tasks',
            apiPath: '/tasks/',
            method: 'POST'
        },
        GET: {
            serverPath: '/api/tasks/:id',
            apiPath: '/tasks/:id',
            method: 'GET'
        },
        UPDATE: {
            serverPath: '/api/tasks/:id',
            apiPath: '/tasks/:id',
            method: 'PUT'
        },
        DELETE: {
            serverPath: '/api/tasks/:id',
            apiPath: '/tasks/:id',
            method: 'DELETE'
        }
    },
    TRIGGER: {
        LIST: {
            serverPath: '/api/triggers',
            apiPath: '/triggers/',
            method: 'GET'
        },
        CREATE: {
            serverPath: '/api/triggers',
            apiPath: '/triggers/',
            method: 'POST'
        },
        UPDATE: {
            serverPath: '/api/triggers/:id',
            apiPath: '/triggers/:id',
            method: 'PUT'
        },
        DELETE: {
            serverPath: '/api/triggers/:id',
            apiPath: '/triggers/:id',
            method: 'DELETE'
        }
    }
} satisfies Record<string, Record<string, ApiRouteDefinition>>
