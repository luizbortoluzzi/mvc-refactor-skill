// Erros de domínio: não conhecem HTTP. O middleware errorHandler traduz cada um em status.
class AppError extends Error {
    constructor(message, options) {
        super(message, options);
        this.name = this.constructor.name;
    }
}

class ValidationError extends AppError {}
class NotFoundError extends AppError {}
class PaymentDeniedError extends AppError {}
class UnauthorizedError extends AppError {}

// Falha de persistência em uma etapa conhecida: a mensagem é segura para o cliente,
// a causa original fica em `cause` e vai só para o log.
class PersistenceError extends AppError {}

// Executa uma etapa e converte falhas inesperadas em PersistenceError com a mensagem da etapa.
async function atStep(message, work) {
    try {
        return await work();
    } catch (err) {
        if (err instanceof AppError) throw err;
        throw new PersistenceError(message, { cause: err });
    }
}

module.exports = {
    AppError,
    ValidationError,
    NotFoundError,
    PaymentDeniedError,
    UnauthorizedError,
    PersistenceError,
    atStep,
};
