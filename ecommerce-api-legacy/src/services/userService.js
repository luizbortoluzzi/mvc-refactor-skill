const { atStep } = require('../lib/errors');

class UserService {
    constructor({ db, users, enrollments, payments }) {
        Object.assign(this, { db, users, enrollments, payments });
    }

    // Remove o usuário com suas matrículas e pagamentos na mesma transação: nada fica órfão.
    async deleteUser(userId) {
        await atStep('Erro DB', () =>
            this.db.transaction(async () => {
                await this.payments.deleteByUserId(userId);
                await this.enrollments.deleteByUserId(userId);
                await this.users.deleteById(userId);
            }),
        );
    }
}

module.exports = { UserService };
