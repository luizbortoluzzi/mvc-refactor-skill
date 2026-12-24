const { NotFoundError, PaymentDeniedError, atStep } = require('../lib/errors');
const { hashPassword, randomPassword } = require('../lib/password');
const { PAYMENT_STATUS } = require('../models/paymentModel');

class CheckoutService {
    constructor({ db, users, courses, enrollments, payments, auditLogs, paymentGateway, logger }) {
        Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, paymentGateway, logger });
    }

    // Ordem do fluxo original: curso → usuário (criado se não existir) → pagamento → matrícula.
    // Um pagamento recusado mantém o usuário recém-criado, como antes.
    async checkout({ name, email, password, courseId, cardNumber }) {
        const course = await this.findCourse(courseId);
        const userId = await this.findOrCreateUser({ name, email, password });

        const status = await this.paymentGateway.charge({ cardNumber, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeniedError('Pagamento recusado');

        const enrollmentId = await this.db.transaction(async () => {
            const newEnrollmentId = await atStep('Erro Matrícula', () => this.enrollments.create({ userId, courseId: course.id }));
            await atStep('Erro Pagamento', () => this.payments.create({ enrollmentId: newEnrollmentId, amount: course.price, status }));
            await atStep('Erro DB', () => this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`));
            return newEnrollmentId;
        });

        return { enrollmentId };
    }

    async findCourse(courseId) {
        let course;
        try {
            course = await this.courses.findActiveById(courseId);
        } catch (err) {
            // Contrato preservado: no original, erro de banco nesta etapa também respondia 404.
            this.logger.error('Falha ao buscar curso', err);
        }
        if (!course) throw new NotFoundError('Curso não encontrado');
        return course;
    }

    async findOrCreateUser({ name, email, password }) {
        const existingId = await atStep('Erro DB', () => this.users.findIdByEmail(email));
        if (existingId !== null) return existingId;

        const passwordHash = await hashPassword(password || randomPassword());
        return this.db.transaction(async () => {
            // Revalida dentro da transação: outro request pode ter criado o usuário no meio-tempo.
            const raceId = await atStep('Erro DB', () => this.users.findIdByEmail(email));
            if (raceId !== null) return raceId;
            return atStep('Erro ao criar usuário', () => this.users.create({ name, email, passwordHash }));
        });
    }
}

module.exports = { CheckoutService };
