from database import commit, db
from exceptions import NotFoundError, ValidationError
from models.category import DEFAULT_COLOR, Category
from models.task import Task


def _get_or_404(category_id):
    category = Category.get(category_id)
    if not category:
        raise NotFoundError('Categoria não encontrada')
    return category


def list_categories():
    task_counts = Task.count_by_category()
    result = []
    for category in Category.all():
        data = category.to_dict()
        data['task_count'] = task_counts.get(category.id, 0)
        result.append(data)
    return result


def create_category(data):
    if not data:
        raise ValidationError('Dados inválidos')
    name = data.get('name')
    if not name:
        raise ValidationError('Nome é obrigatório')

    category = Category(
        name=name,
        description=data.get('description', ''),
        color=data.get('color', DEFAULT_COLOR),
    )
    db.session.add(category)
    commit('Erro ao criar categoria')
    return category.to_dict()


def update_category(category_id, read_body):
    """read_body só é chamado depois de confirmar que o registro existe."""
    category = _get_or_404(category_id)
    data = read_body()
    if data is None:
        raise ValidationError('Dados inválidos')

    for field in ('name', 'description', 'color'):
        if field in data:
            setattr(category, field, data[field])

    commit('Erro ao atualizar')
    return category.to_dict()


def delete_category(category_id):
    category = _get_or_404(category_id)
    db.session.delete(category)
    commit('Erro ao deletar')
    return {'message': 'Categoria deletada'}
