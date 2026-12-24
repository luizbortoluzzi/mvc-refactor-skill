import logging
from datetime import datetime

from database import commit, db
from exceptions import NotFoundError, ValidationError
from models.category import Category
from models.clock import utcnow
from models.task import (DEFAULT_PRIORITY, DEFAULT_STATUS, DUE_DATE_FORMAT, PRIORITY_MAX,
                         PRIORITY_MIN, STATUSES, TITLE_MAX_LENGTH, TITLE_MIN_LENGTH, Task)
from models.user import User

logger = logging.getLogger(__name__)


# --- validação -------------------------------------------------------------

def _require_body(data):
    if not data:
        raise ValidationError('Dados inválidos')


def _validate_title_length(title):
    try:
        length = len(title)
    except TypeError:
        raise ValidationError('Título inválido')
    if length < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if length > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')


def _validate_status(status):
    if status not in STATUSES:
        raise ValidationError('Status inválido')


def _validate_priority(priority):
    if not isinstance(priority, (int, float)):
        raise ValidationError('Prioridade inválida')
    if priority < PRIORITY_MIN or priority > PRIORITY_MAX:
        raise ValidationError(f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}')


def _ensure_user_exists(user_id):
    if user_id and not User.get(user_id):
        raise NotFoundError('Usuário não encontrado')


def _ensure_category_exists(category_id):
    if category_id and not Category.get(category_id):
        raise NotFoundError('Categoria não encontrada')


def _parse_due_date(raw, error_message):
    try:
        return datetime.strptime(raw, DUE_DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(error_message)


def _get_or_404(task_id):
    task = Task.get(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    return task


# --- casos de uso ----------------------------------------------------------

def list_tasks():
    now = utcnow()
    result = []
    for task in Task.all_with_relations():
        data = task.to_dict()
        data['overdue'] = task.is_overdue(now)
        data['user_name'] = task.user.name if task.user else None
        data['category_name'] = task.category.name if task.category else None
        result.append(data)
    return result


def get_task(task_id):
    task = _get_or_404(task_id)
    data = task.to_dict()
    data['overdue'] = task.is_overdue()
    return data


def create_task(data):
    _require_body(data)

    title = data.get('title')
    if not title:
        raise ValidationError('Título é obrigatório')
    _validate_title_length(title)

    status = data.get('status', DEFAULT_STATUS)
    priority = data.get('priority', DEFAULT_PRIORITY)
    user_id = data.get('user_id')
    category_id = data.get('category_id')
    due_date = data.get('due_date')
    tags = data.get('tags')

    _validate_status(status)
    _validate_priority(priority)
    _ensure_user_exists(user_id)
    _ensure_category_exists(category_id)

    task = Task(
        title=title,
        description=data.get('description', ''),
        status=status,
        priority=priority,
        user_id=user_id,
        category_id=category_id,
    )
    if due_date:
        task.due_date = _parse_due_date(due_date, 'Formato de data inválido. Use YYYY-MM-DD')
    if tags:
        task.tags = Task.join_tags(tags)

    db.session.add(task)
    commit('Erro ao criar task')
    logger.info('Task criada: %s - %s', task.id, task.title)
    return task.to_dict()


def update_task(task_id, read_body):
    """read_body só é chamado depois de confirmar que o registro existe."""
    task = _get_or_404(task_id)
    data = read_body()
    _require_body(data)

    changes = {}
    if 'title' in data:
        _validate_title_length(data['title'])
        changes['title'] = data['title']
    if 'description' in data:
        changes['description'] = data['description']
    if 'status' in data:
        _validate_status(data['status'])
        changes['status'] = data['status']
    if 'priority' in data:
        _validate_priority(data['priority'])
        changes['priority'] = data['priority']
    if 'user_id' in data:
        _ensure_user_exists(data['user_id'])
        changes['user_id'] = data['user_id']
    if 'category_id' in data:
        _ensure_category_exists(data['category_id'])
        changes['category_id'] = data['category_id']
    if 'due_date' in data:
        raw = data['due_date']
        changes['due_date'] = _parse_due_date(raw, 'Formato de data inválido') if raw else None
    if 'tags' in data:
        changes['tags'] = Task.join_tags(data['tags'])

    for field, value in changes.items():
        setattr(task, field, value)
    task.updated_at = utcnow()

    commit('Erro ao atualizar')
    logger.info('Task atualizada: %s', task.id)
    return task.to_dict()


def delete_task(task_id):
    task = _get_or_404(task_id)
    db.session.delete(task)
    commit('Erro ao deletar')
    logger.info('Task deletada: %s', task_id)
    return {'message': 'Task deletada com sucesso'}


def _optional_int(raw):
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        raise ValidationError('Parâmetro inválido')


def search_tasks(args):
    priority = _optional_int(args.get('priority', ''))
    user_id = _optional_int(args.get('user_id', ''))
    tasks = Task.search(text=args.get('q', ''), status=args.get('status', ''),
                        priority=priority, user_id=user_id)
    return [task.to_dict() for task in tasks]


def task_stats():
    by_status = Task.count_by_status()
    total = sum(by_status.values())
    done = by_status.get('done', 0)
    return {
        'total': total,
        'pending': by_status.get('pending', 0),
        'in_progress': by_status.get('in_progress', 0),
        'done': done,
        'cancelled': by_status.get('cancelled', 0),
        'overdue': Task.count(Task.overdue_condition()),
        'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
    }
