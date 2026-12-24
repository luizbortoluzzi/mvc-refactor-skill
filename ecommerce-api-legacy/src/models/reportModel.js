const { PAYMENT_STATUS } = require('./paymentModel');

const UNKNOWN_STUDENT = 'Unknown';

// Uma única query, independente do número de matrículas. LEFT JOIN preserva cursos
// sem alunos e matrículas cujo usuário ou pagamento não existe mais.
const FINANCIAL_ROWS_SQL = `
SELECT c.id    AS course_id,
       c.title AS course_title,
       e.id    AS enrollment_id,
       u.name  AS student_name,
       p.amount AS payment_amount,
       p.status AS payment_status
FROM courses c
LEFT JOIN enrollments e ON e.course_id = c.id
LEFT JOIN users u ON u.id = e.user_id
LEFT JOIN payments p ON p.id = (SELECT MIN(id) FROM payments WHERE enrollment_id = e.id)
ORDER BY c.id, e.id
`;

// Receita conta só pagamentos PAID; "paid" mostra o valor do pagamento, qualquer que seja o status.
function buildFinancialReport(rows) {
    const byCourse = new Map();
    for (const row of rows) {
        if (!byCourse.has(row.course_id)) {
            byCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;

        const entry = byCourse.get(row.course_id);
        const hasPayment = row.payment_amount !== null;
        if (hasPayment && row.payment_status === PAYMENT_STATUS.PAID) {
            entry.revenue += row.payment_amount;
        }
        entry.students.push({
            student: row.student_name ?? UNKNOWN_STUDENT,
            paid: hasPayment ? row.payment_amount : 0,
        });
    }
    return [...byCourse.values()];
}

class ReportModel {
    constructor(db) {
        this.db = db;
    }

    async financialReport() {
        return buildFinancialReport(await this.db.all(FINANCIAL_ROWS_SQL));
    }
}

module.exports = { ReportModel };
