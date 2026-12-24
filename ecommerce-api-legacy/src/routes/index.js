const express = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

function createRouter({ checkoutController, reportController, userController, requireAdmin }) {
    const router = express.Router();

    router.post('/api/checkout', asyncHandler(checkoutController.create));
    router.get('/api/admin/financial-report', requireAdmin, asyncHandler(reportController.financial));
    router.delete('/api/users/:id', requireAdmin, asyncHandler(userController.remove));

    return router;
}

module.exports = { createRouter };
