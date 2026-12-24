// Logger mínimo com níveis. Não registre cartão, senha ou chave.
const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };

function createLogger({ level = 'info', sink = console } = {}) {
    const threshold = LEVELS[level] ?? LEVELS.info;

    const write = (lvl, message, extra) => {
        if (LEVELS[lvl] < threshold) return;
        const line = `${new Date().toISOString()} ${lvl.toUpperCase()} ${message}`;
        const out = lvl === 'error' || lvl === 'warn' ? sink.error : sink.log;
        if (extra !== undefined) out(line, extra);
        else out(line);
    };

    return {
        debug: (msg, extra) => write('debug', msg, extra),
        info: (msg, extra) => write('info', msg, extra),
        warn: (msg, extra) => write('warn', msg, extra),
        error: (msg, extra) => write('error', msg, extra),
    };
}

module.exports = { createLogger };
