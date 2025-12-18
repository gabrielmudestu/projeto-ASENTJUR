from flask import Flask, render_template, request, redirect, url_for, session, flash
import pandas as pd
from logger_config import sistema_logger


app = Flask(__name__)
# Chave secreta para gerenciar sessões (MUITO IMPORTANTE para produção!)
app.secret_key = 'sua_chave_secreta_aqui'

# --- Configuração de Dados ---
# Cabeçalhos da sua planilha para o DataFrame/CSV
COLUNAS = [
    'MUNICIPIO ID', 'MUNICIPIO', 'DISTRITO', 'EMPRESA', 'CNPJ', 
    'PROCESSO SEI', 'STATUS DE ASSENTAMENTO', 'OBSERVAÇÕES', 
    'RAMO DE ATIVIDADE', 'EMPREGOS GERADOS', 'OBSERVAÇÕES_1', 
    'QUADRA', 'MÓDULO(S)', 'QTD. MÓDULOS', 'TAMANHO(M²)', 
    'MATRÍCULA(S)', 'OBSEVAÇÕES', 'DATA ESCRITURAÇÃO', 
    'DATA CONTRATO DE COMPRA E VENDA', 'AÇÃO JUDICIAL', 
    'TAXA E OCUPAÇÃO DO IMÓVEL(%)', 'IMÓVEL REGULAR/IRREGULAR', 
    'IRREGULARIDADES?', 'ÚLTIMA VISTORIA', 'OBSERVAÇÕES_2', 
    'ATUALIZADO', 'OBSERVAÇÕES_3', 'PROCESSO JUDICIAL', 
    'STATUS', 'ASSUNTO JUDICIAL'
]

# Nome do arquivo de destino onde os dados serão salvos
OUTPUT_CSV = 'dados_salvos.csv'

# --- Rotas e Funções ---

@app.before_request
def before_request_func():
    """
    Verifica se o usuário está logado, permitindo acesso à tela de login 
    e aos arquivos estáticos (CSS, Imagens).
    """
    # Lista de endpoints que NÃO precisam de login
    caminhos_livres = ['login', 'static']
    
    if 'username' not in session and request.endpoint not in caminhos_livres:
        return redirect(url_for('login'))

@app.route('/')
def index():
    """
    Rota inicial que redireciona para o formulário de cadastro após o login.
    """
    return redirect(url_for('cadastro'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Tela e lógica de Login.
    """
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # *** Lógica de Autenticação Simples ***
        # Em um projeto real, você usaria um banco de dados
        if username == 'admin' and password == '12345':
            session['username'] = username
            
            # --- LOGGING DO ACESSO ---
            # Registra o acesso bem-sucedido
            ip_address = request.remote_addr
            sistema_logger.info(f"Usuário '{username}' logou com sucesso. IP: {ip_address}")
            
            flash('Login bem-sucedido!', 'success')
            return redirect(url_for('cadastro'))
        else:
            # Registra a tentativa de login falha
            ip_address = request.remote_addr
            sistema_logger.warning(f"Tentativa de login falha para o usuário '{username}'. IP: {ip_address}")
            
            flash('Usuário ou senha inválidos!', 'danger')
            return render_template('login.html')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    """
    Função de Logout.
    """
    if 'username' in session:
        username = session['username']
        # --- LOGGING DO LOGOUT ---
        sistema_logger.info(f"Usuário '{username}' fez logout.")
        session.pop('username', None)
        flash('Você saiu do sistema.', 'info')
        
    return redirect(url_for('login'))


@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    """
    Tela e lógica para o preenchimento de dados da planilha.
    """
    username = session.get('username')
    
    if request.method == 'POST':
        # 1. Coleta os dados do formulário
        dados_formulario = {coluna: request.form.get(coluna, '') for coluna in COLUNAS}
        
        # Adiciona metadados de quem e quando salvou
        dados_formulario['USUARIO_REGISTRO'] = username
        dados_formulario['DATA_REGISTRO'] = pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')

        # 2. Cria um DataFrame com os dados
        novo_registro = pd.DataFrame([dados_formulario])
        
        # 3. Salva no CSV
        try:
            # Verifica se o arquivo existe para saber se deve incluir o cabeçalho
            header = not pd.io.common.file_exists(OUTPUT_CSV)
            
            novo_registro.to_csv(OUTPUT_CSV, mode='a', index=False, header=header, encoding='utf-8', sep=';')
            
            # --- LOGGING DO SALVAMENTO ---
            sistema_logger.info(f"Usuário '{username}' salvou novo registro para a EMPRESA: {dados_formulario['EMPRESA']}")
            flash('Dados salvos com sucesso!', 'success')
            
        except Exception as e:
            sistema_logger.error(f"Erro ao salvar dados por '{username}': {e}")
            flash(f'Erro ao salvar dados: {e}', 'danger')
        
        return redirect(url_for('cadastro'))
  
    # Para requisições GET, exibe o formulário
    return render_template('cadastro.html', colunas=COLUNAS, username=username)


if __name__ == '__main__':
    # Cria os arquivos de dados e log se não existirem
    if not pd.io.common.file_exists(OUTPUT_CSV):
        pd.DataFrame(columns=COLUNAS).to_csv(OUTPUT_CSV, index=False, sep=';')
        
    sistema_logger.info("Aplicação Flask iniciada.")
    app.run(debug=True)