const { PAYMENT_STATUS } = require('../models/paymentModel');

// Gateway simulado: cartões iniciados por "4" são aprovados. Nenhuma chamada externa é feita.
const APPROVED_CARD_PREFIX = '4';

function maskCard(cardNumber) {
    return `****${cardNumber.slice(-4)}`;
}

function createPaymentGateway({ logger }) {
    return {
        async charge({ cardNumber, amount }) {
            const status = cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
            logger.info(`Pagamento de ${amount} no cartão ${maskCard(cardNumber)}: ${status}`);
            return status;
        },
    };
}

module.exports = { createPaymentGateway };
