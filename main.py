import psycopg2
import csv

def get_tables_and_columns(db_params):
    """
    Retorna uma matriz contendo o nome da tabela e suas colunas com tipos de dados.
    """
    query = """
    SELECT table_name, 
       string_agg(column_name || ' ' || data_type, ', ' ORDER BY ordinal_position) AS columns
FROM information_schema.columns
WHERE table_schema = 'public'
GROUP BY table_name;
    """

    connection = None
    try:
        connection = psycopg2.connect(**db_params)
        cursor = connection.cursor()
        cursor.execute(query)
        result = cursor.fetchall()
        cursor.close()
        return [[row[0]] + row[1].split(', ') for row in result]
    except Exception as e:
        print(f"Erro ao recuperar tabelas e colunas: {e}")
    finally:
        if connection:
            connection.close()

def insert_data_into_db2(db_params_2, table_matrices):
    """
    Insere os dados do banco 1 no banco 2 utilizando o dblink.
    Gera um CSV com as tabelas que apresentaram erro.
    """
    import csv

    connection = None
    error_tables = []  # Lista para rastrear tabelas com erros

    try:
        connection = psycopg2.connect(**db_params_2)
        cursor = connection.cursor()

        # Executa o get_usuario
        get_usuario_query = "select get_usuario(1);"
        print(f"Executando query get_usuario(1)")
        cursor.execute(get_usuario_query)

        for table in table_matrices:
            table_name = table[0]
            try:
                

                # Inicia uma transação para cada tabela
                cursor.execute("BEGIN;")
                
                # Dar disable nas triggers da tabela
                disable_query = f"ALTER TABLE {table_name} DISABLE TRIGGER ALL;"
                print(f"Executando query de disable para a tabela: {table_name}")
                cursor.execute(disable_query)
                
                # DELETE para limpar os dados da tabela
                delete_query = f"DELETE FROM {table_name};"
                print(f"Executando query de delete para a tabela: {table_name}")
                cursor.execute(delete_query)

                # INSERT com dblink
                # Recupera os nomes das colunas apenas (sem tipos), anteriormente estava 'coluna int4' (exemplo), passado para só 'coluna'
                column_names = [col.split()[0] for col in table[1:]]

                # Monta o INSERT e SELECT com as coluna
                columns_list = ', '.join(column_names)
                select_list = ', '.join(column_names)

                insert_query = f"""
                INSERT INTO {table_name}({columns_list})
                SELECT {select_list}
                FROM dblink(
                    'host= 26.94.134.116 dbname=point_utilidades user=postgres password=teste55 port=7586',
                    'SELECT {select_list} FROM {table_name}'
                ) AS t({', '.join(table[1:])});
                """
                print(f"Executando insert para a tabela: {table_name}.")
                cursor.execute(insert_query)
                connection.commit()
            except Exception as e:
                # Faz o rollback em caso de erro
                print(f"Erro ao processar tabela {table_name}: {e}")
                connection.rollback()

                # Adiciona tabela com erro e descrição detalhada à lista
                error_tables.append({
                    'table_name': table_name,
                    'error': str(e)
                })
            finally:
                print(f"Processamento finalizado para a tabela: {table_name}")

        # Gera o arquivo CSV com as tabelas que apresentaram erro
        if error_tables:
            csv_file_path = 'tabelas_com_erro.csv'
            with open(csv_file_path, mode='w', newline='') as csvfile:
                fieldnames = ['table_name', 'error']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                writer.writeheader()
                writer.writerows(error_tables)

            print(f"Arquivo '{csv_file_path}' gerado com sucesso com os erros das tabelas.")

        print("Processo concluído com sucesso no banco destino.")
    except Exception as e:
        print(f"Erro geral ao processar dados no banco destino: {e}")
    finally:
        if connection:
            connection.close()


def main():
    # Parâmetros de conexão do banco de dados origem
    db1_params = {
        'dbname': 'point_utilidades',
        'user': 'postgres',
        'password': 'teste55',
        'host': '26.94.134.116',
        'port': '7586'
    }

    # Parâmetros de conexão do banco de dados destino
    db2_params = {
        'dbname': 'point_utilidades',
        'user': 'postgres',
        'password': 'teste55',
        'host': '127.0.0.1',
        'port': '7586'
    }

    # Passo 1: Obter matriz do banco de dados 1
    print("Obtendo tabelas e colunas do banco de dados origem...")
    table_matrices = get_tables_and_columns(db1_params)

    # Passo 2: Imprimir matriz
    print("Matriz de tabelas e colunas:")
    for table in table_matrices:
        print(table)

    # Passo 3: Inserir dados no banco de dados 2
    print("Inserindo dados no banco de dados destino...")
    insert_data_into_db2(db2_params, table_matrices)



if __name__ == "__main__":
    main()
