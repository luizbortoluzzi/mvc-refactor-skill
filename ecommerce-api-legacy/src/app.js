// Composition root: lê a configuração, abre o banco, monta dependências e rotas.
const express = require('express');
const { loadSettings } = require('./config/settings');
const { createLogger } = require('./lib/logger');
const { Database } = require('./database/connection');
const { createSchema } = require('./database/schema');
const { seed } = require('./database/seed');
const { UserModel } = require('./models/userModel');
const { CourseModel } = require('./models/courseModel');
const { EnrollmentModel } = require('./models/enrollmentModel');
const { PaymentModel } = require('./models/paymentModel');
const { AuditLogModel } = require('./models/auditLogModel');
const { ReportModel } = require('./models/reportModel');
const { createPaymentGateway } = require('./services/paymentGateway');
const { CheckoutService } = require('./services/checkoutService');
const { UserService } = require('./services/userService');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createReportController } = require('./controllers/reportController');
const { createUserController } = require('./controllers/userController');
const { createRouter } = require('./routes');
const { createRequireAdmin } = require('./middlewares/requireAdmin');
const { createErrorHandler } = require('./middlewares/errorHandler');

function createApp({ db, settings, logger }) {
    const users = new UserModel(db);
    const courses = new CourseModel(db);
    const enrollments = new EnrollmentModel(db);
    const payments = new PaymentModel(db);
    const auditLogs = new AuditLogModel(db);
    const reports = new ReportModel(db);

    const paymentGateway = createPaymentGateway({ logger });
    const checkoutService = new CheckoutService({ db, users, courses, enrollments, payments, auditLogs, paymentGateway, logger });
    const userService = new UserService({ db, users, enrollments, payments });

    const app = express();
    app.use(express.json());
    app.use(
        createRouter({
            checkoutController: createCheckoutController({ checkoutService }),
            reportController: createReportController({ reports }),
            userController: createUserController({ userService }),
            requireAdmin: createRequireAdmin(settings.adminToken),
        }),
    );
    app.use(createErrorHandler({ logger }));
    return app;
}

async function main() {
    const settings = loadSettings();
    const logger = createLogger({ level: settings.logLevel });

    const db = await Database.open(settings.databasePath);
    await createSchema(db);
    await seed(db);

    if (!settings.adminToken) {
        logger.warn('ADMIN_TOKEN não definido: rotas administrativas bloqueadas');
    }

    const app = createApp({ db, settings, logger });
    const server = app.listen(settings.port, settings.host, () => {
        logger.info(`LMS API rodando em http://${settings.host}:${settings.port}`);
    });
    server.on('error', (err) => {
        logger.error('Falha ao iniciar o servidor', err);
        process.exit(1);
    });
}

if (require.main === module) {
    main().catch((err) => {
        createLogger().error('Falha no boot', err);
        process.exit(1);
    });
}

module.exports = { createApp };
