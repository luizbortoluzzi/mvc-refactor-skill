const {
    AppError,
    ValidationError,
    NotFoundError,
    PaymentDeniedError,
    UnauthorizedError,
    PersistenceError,
} = require('../lib/errors');

const STATUS_BY_ERROR = new Map([
    [ValidationError, 400],
    [PaymentDeniedError, 400],
    [UnauthorizedError, 401],
    [NotFoundError, 404],
    [PersistenceError, 500],
]);

function statusFor(err) {
    for (const [ErrorType, status] of STATUS_BY_ERROR) {
        if (err instanceof ErrorType) return status;
    }
    return 500;
}

// Envelope do projeto: texto puro.
function createErrorHandler({ logger }) {
    // O Express reconhece o middleware de erro pela aridade 4: `next` precisa estar na assinatura.
    return (err, req, res, next) => {
        if (res.headersSent) return next(err);

        if (err instanceof AppError) {
            const status = statusFor(err);
            if (status >= 500) logger.error(`${req.method} ${req.path}: ${err.message}`, err.cause ?? err);
            return res.status(status).send(err.message);
        }

        // Erros do próprio Express (ex.: JSON malformado, 4xx com `status`) mantêm a resposta padrão do framework.
        if (err.status || err.statusCode) return next(err);

        logger.error(`${req.method} ${req.path}: erro não tratado`, err);
        return res.status(500).send('Erro interno');
    };
}

module.exports = { createErrorHandler };
