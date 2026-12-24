import logging

from database import commit, db
from exceptions import (AuthenticationError, ConflictError, ForbiddenError, NotFoundError,
                        ValidationError)
from models.clock import utcnow
from models.task import Task
from models.user import DEFAULT_ROLE, MIN_PASSWORD_LENGTH, ROLES, User

logger = logging.getLogger(__name__)


def _require_body(data):
    if not data:
        raise ValidationError('Dados inválidos')


def _get_or_404(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def _validate_role(role):
    if role not in ROLES:
        raise ValidationError('Role inválido')


def list_users():
    task_counts = Task.totals_by_user()
    result = []
    for user in User.all():
        data = user.to_dict()
        data['task_count'] = task_counts.get(user.id, (0, 0))[0]
        result.append(data)
    return result


def get_user(user_id):
    user = _get_or_404(user_id)
    data = user.to_dict()
    data['tasks'] = [task.to_dict() for task in Task.for_user(user_id)]
    return data


def create_user(data):
    _require_body(data)

    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', DEFAULT_ROLE)

    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    if not User.is_valid_email(email):
        raise ValidationError('Email inválido')
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    if User.find_by_email(email):
        raise ConflictError('Email já cadastrado')
    _validate_role(role)

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    commit('Erro ao criar usuário')
    logger.info('Usuário criado: %s - %s', user.id, user.name)
    return user.to_dict()


def update_user(user_id, read_body):
    """read_body só é chamado depois de confirmar que o registro existe."""
    user = _get_or_404(user_id)
    data = read_body()
    _require_body(data)

    changes = {}
    if 'name' in data:
        changes['name'] = data['name']
    if 'email' in data:
        if not User.is_valid_email(data['email']):
            raise ValidationError('Email inválido')
        existing = User.find_by_email(data['email'])
        if existing and existing.id != user_id:
            raise ConflictError('Email já cadastrado')
        changes['email'] = data['email']
    if 'password' in data:
        if len(data['password']) < MIN_PASSWORD_LENGTH:
            raise ValidationError('Senha muito curta')
    if 'role' in data:
        _validate_role(data['role'])
        changes['role'] = data['role']
    if 'active' in data:
        changes['active'] = data['active']

    for field, value in changes.items():
        setattr(user, field, value)
    if 'password' in data:
        user.set_password(data['password'])

    commit('Erro ao atualizar')
    return user.to_dict()


def delete_user(user_id):
    user = _get_or_404(user_id)
    Task.delete_for_user(user_id)
    db.session.delete(user)
    commit('Erro ao deletar')
    logger.info('Usuário deletado: %s', user_id)
    return {'message': 'Usuário deletado com sucesso'}


def list_user_tasks(user_id):
    _get_or_404(user_id)
    now = utcnow()
    return [task.to_summary_dict(now) for task in Task.for_user(user_id)]


def login(data, auth_service):
    _require_body(data)

    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')

    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        raise AuthenticationError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    if user.has_legacy_password():
        user.set_password(password)
        commit('Erro interno')
        logger.info('Senha do usuário %s migrada para o hash atual', user.id)

    return {
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': auth_service.issue_token(user),
    }
