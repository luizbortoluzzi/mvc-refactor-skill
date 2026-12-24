const { ValidationError } = require('../lib/errors');

const isNonStringValue = (value) => Boolean(value) && typeof value !== 'string';

// Campos do contrato: usr, eml, pwd (opcional), c_id, card.
// Mesma regra de presença do original; além dela, só rejeita os tipos que derrubavam o processo.
function parseCheckoutBody(body = {}) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = body;
    if (!name || !email || !courseId || !cardNumber) throw new ValidationError('Bad Request');
    if (typeof cardNumber !== 'string' || isNonStringValue(password)) throw new ValidationError('Bad Request');
    return { name, email, password, courseId, cardNumber };
}

function createCheckoutController({ checkoutService }) {
    return {
        async create(req, res) {
            const { enrollmentId } = await checkoutService.checkout(parseCheckoutBody(req.body));
            res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
        },
    };
}

module.exports = { createCheckoutController };
