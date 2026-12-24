const sqlite3 = require('sqlite3');

// Envolve o driver de callbacks do sqlite3 em promises, preservando lastID/changes.
class Database {
    constructor(raw) {
        this.raw = raw;
        // A conexão é única: transações são enfileiradas para que comandos de
        // requests diferentes não se intercalem dentro do mesmo BEGIN/COMMIT.
        // Toda escrita da aplicação passa por transaction().
        this.queue = Promise.resolve();
    }

    static open(path) {
        return new Promise((resolve, reject) => {
            const raw = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(new Database(raw))));
        });
    }

    run(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.raw.run(sql, params, function onRun(err) {
                if (err) return reject(err);
                return resolve({ lastID: this.lastID, changes: this.changes });
            });
        });
    }

    get(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
        });
    }

    all(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
        });
    }

    exec(sql) {
        return new Promise((resolve, reject) => {
            this.raw.exec(sql, (err) => (err ? reject(err) : resolve()));
        });
    }

    // Executa `work` entre BEGIN e COMMIT; qualquer exceção faz ROLLBACK e é relançada.
    transaction(work) {
        const result = this.queue.then(async () => {
            await this.run('BEGIN');
            try {
                const value = await work();
                await this.run('COMMIT');
                return value;
            } catch (err) {
                await this.run('ROLLBACK').catch(() => {});
                throw err;
            }
        });
        this.queue = result.catch(() => {});
        return result;
    }

    close() {
        return new Promise((resolve, reject) => {
            this.raw.close((err) => (err ? reject(err) : resolve()));
        });
    }
}

module.exports = { Database };
