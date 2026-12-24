const { atStep } = require('../lib/errors');

function createReportController({ reports }) {
    return {
        async financial(req, res) {
            res.json(await atStep('Erro DB', () => reports.financialReport()));
        },
    };
}

module.exports = { createReportController };
