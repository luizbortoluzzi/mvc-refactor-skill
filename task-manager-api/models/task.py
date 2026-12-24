from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import joinedload

from database import db
from models.clock import utcnow

STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
CLOSED_STATUSES = ('done', 'cancelled')
DEFAULT_STATUS = 'pending'
PRIORITY_MIN = 1
PRIORITY_MAX = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2
TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200
DUE_DATE_FORMAT = '%Y-%m-%d'
TAG_SEPARATOR = ','


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # --- regras da entidade -------------------------------------------------

    def is_overdue(self, now=None):
        if not self.due_date:
            return False
        return self.due_date < (now or utcnow()) and self.status not in CLOSED_STATUSES

    def days_overdue(self, now=None):
        return ((now or utcnow()) - self.due_date).days

    @classmethod
    def overdue_condition(cls, now=None):
        return and_(cls.due_date.is_not(None),
                    cls.due_date < (now or utcnow()),
                    cls.status.not_in(CLOSED_STATUSES))

    @staticmethod
    def join_tags(tags):
        return TAG_SEPARATOR.join(tags) if isinstance(tags, list) else tags

    # --- consultas ----------------------------------------------------------

    @classmethod
    def get(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def all_with_relations(cls):
        stmt = (select(cls)
                .options(joinedload(cls.user), joinedload(cls.category))
                .order_by(cls.id))
        return db.session.scalars(stmt).all()

    @classmethod
    def for_user(cls, user_id):
        return db.session.scalars(select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        stmt = select(cls)
        if text:
            pattern = f'%{text}%'
            stmt = stmt.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.scalars(stmt.order_by(cls.id)).all()

    @classmethod
    def count(cls, *conditions):
        return db.session.scalar(select(func.count(cls.id)).where(*conditions))

    @classmethod
    def count_by_status(cls):
        rows = db.session.execute(select(cls.status, func.count(cls.id)).group_by(cls.status))
        return {status: total for status, total in rows}

    @classmethod
    def count_by_priority(cls):
        rows = db.session.execute(select(cls.priority, func.count(cls.id)).group_by(cls.priority))
        return {priority: total for priority, total in rows}

    @classmethod
    def overdue(cls, now=None):
        stmt = select(cls).where(cls.overdue_condition(now)).order_by(cls.id)
        return db.session.scalars(stmt).all()

    @classmethod
    def totals_by_user(cls):
        """{user_id: (total, concluídas)} em uma única consulta."""
        done = func.sum(case((cls.status == 'done', 1), else_=0))
        rows = db.session.execute(
            select(cls.user_id, func.count(cls.id), done).group_by(cls.user_id))
        return {user_id: (total, completed or 0) for user_id, total, completed in rows}

    @classmethod
    def count_by_category(cls):
        rows = db.session.execute(
            select(cls.category_id, func.count(cls.id)).group_by(cls.category_id))
        return {category_id: total for category_id, total in rows}

    @classmethod
    def delete_for_user(cls, user_id):
        for task in cls.for_user(user_id):
            db.session.delete(task)

    # --- serialização -------------------------------------------------------

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(TAG_SEPARATOR) if self.tags else [],
        }

    def to_summary_dict(self, now=None):
        """Formato reduzido usado em /users/<id>/tasks."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(now),
        }
