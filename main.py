from fastapi import Depends, FastAPI, HTTPException, status
from numpy import record
import pandas as pd
import platform
import socket
from datetime import datetime
import jwt
from jose import JWTError
from passlib.context import CryptContext
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta
from pydantic import BaseModel
from fastapi.security import  OAuth2PasswordRequestForm
from sklearn.model_selection import train_test_split

app  = FastAPI()
df = pd.read_csv('Livros.csv')




#CONSTANTES NECESSÁRIAS PARA AUTENTICAÇÃO JWT
SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

#Banco de dados fake para teste 
fake_users_db = {
    "admin": {
        "username": "admin",
        "hashed_password": "$2b$12$f2gPZPYE3mbCvE46BQylIuTP95USWe3YUw0f1dqF0CO4kuG8dwAW.",  # "admin123"
        "role": "admin"
    },
    "user": {
        "username": "user",
        "hashed_password": "$2b$12$ZoaOt70uHiLZDi8sZZEvMOC0h/nPP7Tzph5oOclTJxvTALAsJONyu",  # "user123"
        "role": "user"
    }
}



# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
security = HTTPBearer()


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str
    role: str


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def authenticate_user(username: str, password: str):
    user = fake_users_db.get(username)
    if not user or not verify_password(password, user["hashed_password"]):
        return None
    return {"username": user["username"], "role": user["role"]}


def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        role = payload.get("role")
        if username is None or role is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return TokenData(username=username, role=role)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def require_admin(user: TokenData = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

# === ROUTES ===

@app.post("/api/v1/auth/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token(data={"sub": user["username"], "role": user["role"]})
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/api/v1/auth/refresh", response_model=Token)
async def refresh_token(current_user: TokenData = Depends(get_current_user)):
    # In produção, usar refresh token separado com validade longa
    new_token = create_access_token(data={"sub": current_user.username, "role": current_user.role})
    return {"access_token": new_token, "token_type": "bearer"}

#Tratamento do banco de dados de livros gerados no scrapping

#Gere um dicionário que será usado num map para converter o star_rating de texto para número
word_to_num = {

'One':1,
'Two':2,
'Three':3,
'Four':4,
'Five':5

}

#Converte o star_rating de texto para número
df['star_rating'] = df['star_rating'].map(word_to_num).astype(int)


#Trata os preços, pra transformar em número
df['prices'] = df['prices'].str.replace('£','').astype(float)

#Cria um encoding para categorias, para virar um feature caso se faça algum modelo de ML
category_price_mean= df.groupby("categories")['prices'].mean()
df['categories_mean_price'] = df['categories'].map(category_price_mean)

#Transforma qtde de livros em estoque em número
df['qtde_in_stocks'] =df['qtde_in_stocks'].astype(int)

#Cria um DF para ser usado em modelos de ML, sendo que o star_rating é a variavel alvo e as outras 3 são os features
df_for_ml = df[['categories_mean_price','prices','qtde_in_stocks','star_rating']]

#Cria dois DF's, um de teste e um de treino
train_df, test_df = train_test_split(df_for_ml, train_size= 0.8 , random_state= 69)

#Endpoints da API


@app.get("/api/v1/books")
def read_books():
    """Lista todos os livros cadastrados"""
    titulos = df['titles'].tolist()
    return titulos



@app.get("/api/v1/books/top-rated")
def top_20_rated_books():
    """Lista os top 20 livros cadastrados de acordo com a pontuação em estrelas"""
    ordered_df = df[['titles','star_rating']].sort_values(by = "star_rating" , ascending= False)
    top_20_books = ordered_df['titles'].head(20)
    return top_20_books.tolist()
    

@app.get("/api/v1/books/{id}")
def read_book_detail(id : int):
    """Busca o livro pela o ID cadastrado no banco de dados"""
    book_information = df.iloc[id]
    return book_information.to_dict()


@app.get("/api/v1/books/")
def read_book_title_or_category(title : str | None = None , categorie :str | None = None ):
    """Filtra os livros pelo título e/ou categoria"""
    if title:
        filtered_df = df.loc[df['titles'].str.contains(title, case = False, na = False)]

    if categorie:
        filtered_df = df.loc[df['categories'].str.contains(categorie, case = False, na = False)]

    return filtered_df.to_dict(orient= 'records')



@app.get("/api/v1/categories")
def list_all_categories():
    """Lista todas as categorias"""
    categorias = df['categories'].drop_duplicates().to_list()
    return categorias


@app.get("/api/v1/health")
def health_check():
    """Checa o status da API"""
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "hostname": socket.gethostname(),
        "system": platform.system(),
        "python_version": platform.python_version(),
        "message": "API is healthy and running!"
    }



@app.get("/api/v1/stats/overview")
def books_stats():
    """Traz estatísticas gerais dos livros"""
    stats = df['star_rating'].describe().to_dict()
    return stats
    

@app.get("/api/v1/stats/categories")
def categories_stats(current_user: TokenData = Depends(get_current_user)):
    """Traz estatísticas gerais das categorias"""
    stats_categories = df.groupby('categories')['star_rating'].describe()
    stats_categories = stats_categories.fillna(0)
    return stats_categories.to_dict(orient="index")


   
@app.get("/api/v1/books/price-range/")
def books_by_price_range(min : float, max :float):
    """Traz o price range dos livros"""
    filtered_df = df[(df['prices'] >= min) & (df['prices'] <= max)]
    return filtered_df.to_dict(orient='records')



#ML routes

@app.get("/api/v1/ml/features")
def get_features():
    """Gera os features"""
    df_copy = df[['prices','categories_mean_price','qtde_in_stocks']]
    return df_copy.to_dict(orient = 'records')

@app.get("/api/v1/ml/training-data")
def get_training_data():
    """Gera os dados de treino"""
    return train_df.to_dict(orient = 'records')

@app.post("/api/v1/ml/predictions")
def send_prediction_rate(predictions: dict):
    """
    Adiciona uma predição

    -**titles** = título do livro
    -**pred_rating** = qtde de estrelas prevista
    """
    titles = predictions.get("title")
    pred_rating = predictions.get("pred_rating")
    return f"Recebido: {titles} - Nota prevista: {pred_rating}"




