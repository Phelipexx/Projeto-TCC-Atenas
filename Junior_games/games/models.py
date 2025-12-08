from .extensions import db 

class Jogo(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    plataforma = db.Column(db.String(50), nullable=False)
# ... (código existente) ...
    preco = db.Column(db.Float, nullable=False)
    descricao = db.Column(db.Text, nullable=False) 
    imagem = db.Column(db.String(200), nullable=True)
# ... (código existente) ...
    
    itens_pedido = db.relationship('ItemPedido', back_populates='jogo', lazy=True)

class Carrinho(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    jogo_id = db.Column(db.Integer, db.ForeignKey('jogo.id'))
    quantidade = db.Column(db.Integer, default=1)
# ... (código existente) ...
    
    jogo = db.relationship('Jogo')

# --- MODELO DE PEDIDO ATUALIZADO ---
class Pedido(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    valor_frete = db.Column(db.Float, nullable=False)
    valor_total = db.Column(db.Float, nullable=False)
# ... (código existente) ...
    tipo_entrega = db.Column(db.String(50), nullable=False) 
    endereco_entrega = db.Column(db.Text, nullable=True) 
    
    nome_comprador = db.Column(db.String(100), nullable=False)
# ... (código existente) ...
    telefone_comprador = db.Column(db.String(20), nullable=False)
    cpf_comprador = db.Column(db.String(20), nullable=False) 
    
    # --- [NOVO] CAMPO DE STATUS ---
    status = db.Column(db.String(50), nullable=False, default='Pendente') # Pendente, Concluído
    # --- FIM DO NOVO CAMPO ---
    
    data_pedido = db.Column(db.DateTime, server_default=db.func.now())
# ... (código existente) ...
    
    itens = db.relationship('ItemPedido', back_populates='pedido', lazy=True, cascade="all, delete-orphan")

# --- MODELO DE ITENS DO PEDIDO ---
class ItemPedido(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey('pedido.id'), nullable=False)
    jogo_id = db.Column(db.Integer, db.ForeignKey('jogo.id'), nullable=False)
# ... (código existente) ...
    quantidade = db.Column(db.Integer, nullable=False)
    preco_unitario = db.Column(db.Float, nullable=False) 
    
# ... (código existente) ...
    pedido = db.relationship('Pedido', back_populates='itens')
    jogo = db.relationship('Jogo', back_populates='itens_pedido')