const crypto = require('node:crypto');
const { UnauthorizedError } = require('../lib/errors');

const ADMIN_TOKEN_HEADER = 'x-admin-token';

const sha256 = (value) => crypto.createHash('sha256').update(value).digest();

// Fail closed: sem ADMIN_TOKEN configurado, ninguém passa.
// Compara os hashes SHA-256 para usar timingSafeEqual com tamanhos iguais.
function createRequireAdmin(adminToken) {
    const expected = adminToken ? sha256(adminToken) : null;
    return (req, res, next) => {
        const received = req.get(ADMIN_TOKEN_HEADER) || '';
        if (!expected || !received || !crypto.timingSafeEqual(sha256(received), expected)) {
            return next(new UnauthorizedError('Não autorizado'));
        }
        return next();
    };
}

module.exports = { createRequireAdmin };
