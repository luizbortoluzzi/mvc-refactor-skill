function createUserController({ userService }) {
    return {
        // Responde 200 mesmo para id inexistente, como o original.
        async remove(req, res) {
            await userService.deleteUser(req.params.id);
            res.send('Usuário deletado.');
        },
    };
}

module.exports = { createUserController };
