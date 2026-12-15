#!/bin/bash
# Roda uma única vez, quando o volume do MySQL é criado.
# O "python manage.py test" cria o banco test_<nome_do_banco>.
# Por padrão o usuário da aplicação só acessa o próprio banco,
# então damos permissão também no banco de testes (sem usar o root na aplicação).
mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "GRANT ALL PRIVILEGES ON \`test_${MYSQL_DATABASE}\`.* TO '${MYSQL_USER}'@'%'; FLUSH PRIVILEGES;"
