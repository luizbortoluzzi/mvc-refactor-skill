// Express 4 não encaminha promises rejeitadas ao middleware de erro sozinho.
const asyncHandler = (handler) => (req, res, next) => Promise.resolve(handler(req, res, next)).catch(next);

module.exports = { asyncHandler };
