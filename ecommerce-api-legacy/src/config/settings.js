// Único ponto que lê o ambiente. Nenhum segredo tem valor padrão.
function parsePort(value) {
    const port = Number.parseInt(value, 10);
    if (!Number.isInteger(port) || port < 0 || port > 65535 || String(port) !== String(value).trim()) {
        throw new Error(`PORT inválida: "${value}"`);
    }
    return port;
}

function loadSettings(env = process.env) {
    return {
        port: parsePort(env.PORT || '3000'),
        host: env.HOST || '127.0.0.1',
        databasePath: env.DATABASE_PATH || ':memory:',
        // Vazio = rotas administrativas bloqueadas para todos (fail closed).
        adminToken: env.ADMIN_TOKEN || '',
        logLevel: env.LOG_LEVEL || 'info',
    };
}

module.exports = { loadSettings };
