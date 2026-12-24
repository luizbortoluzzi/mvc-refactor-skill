from datetime import timedelta

from exceptions import NotFoundError
from models.category import Category
from models.clock import utcnow
from models.task import HIGH_PRIORITY_MAX, Task
from models.user import User

RECENT_ACTIVITY_DAYS = 7
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}


def _completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


def summary_report():
    now = utcnow()
    by_status = Task.count_by_status()
    by_priority = Task.count_by_priority()
    overdue_tasks = Task.overdue(now)
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    totals_by_user = Task.totals_by_user()

    user_productivity = []
    for user in User.all():
        total, completed = totals_by_user.get(user.id, (0, 0))
        user_productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': _completion_rate(completed, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.count(),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': {status: by_status.get(status, 0)
                            for status in ('pending', 'in_progress', 'done', 'cancelled')},
        'tasks_by_priority': {label: by_priority.get(priority, 0)
                              for priority, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [{
                'id': task.id,
                'title': task.title,
                'due_date': str(task.due_date),
                'days_overdue': task.days_overdue(now),
            } for task in overdue_tasks],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= since),
            'tasks_completed_last_7_days': Task.count(Task.status == 'done',
                                                      Task.updated_at >= since),
        },
        'user_productivity': user_productivity,
    }


def user_report(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    tasks = Task.for_user(user_id)
    now = utcnow()
    counts = {status: 0 for status in ('done', 'pending', 'in_progress', 'cancelled')}
    for task in tasks:
        if task.status in counts:
            counts[task.status] += 1
    total = len(tasks)

    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': counts['done'],
            'pending': counts['pending'],
            'in_progress': counts['in_progress'],
            'cancelled': counts['cancelled'],
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': _completion_rate(counts['done'], total),
        },
    }
