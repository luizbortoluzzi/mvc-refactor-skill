const crypto = require('node:crypto');
const { promisify } = require('node:util');

const scrypt = promisify(crypto.scrypt);
const SALT_BYTES = 16;
const KEY_LENGTH = 64;

async function hashPassword(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const key = await scrypt(password, salt, KEY_LENGTH);
    return `scrypt$${salt}$${key.toString('hex')}`;
}

// Usado quando o checkout cria um usuário sem senha: nada de senha padrão conhecida.
function randomPassword() {
    return crypto.randomBytes(24).toString('base64url');
}

module.exports = { hashPassword, randomPassword };
