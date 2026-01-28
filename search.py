from elasticsearch import AsyncElasticsearch
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

es = AsyncElasticsearch(
    "http://elasticsearch:9200",
    request_timeout=30,
    verify_certs=False,
    meta_header=False,
)

INDEX_NAME = "products_ai_search"


async def init_es_index():
    try:
        try:
            await es.indices.get(index=INDEX_NAME)
            print(f"ℹ️ Index '{INDEX_NAME}' already exists.")
        except Exception:
            await es.indices.create(
                index=INDEX_NAME,
                body={
                    "mappings": {
                        "properties": {
                            "id": {"type": "integer"},
                            "title": {"type": "text", "analyzer": "russian"},
                            "description": {"type": "text", "analyzer": "russian"},
                            "price": {"type": "float"},
                            "category_id": {"type": "integer"},
                            "vector": {
                                "type": "dense_vector",
                                "dims": 384,
                                "index": True,
                                "similarity": "cosine"
                            }
                        }
                    }
                }
            )
            print(f"✅ Index '{INDEX_NAME}' created successfully.")
    except Exception as e:
        print(f"❌ Error during ES initialization: {e}")
        if hasattr(e, 'meta'):
            print(f"Status: {e.meta.status}")
        raise e

def generate_embedding(text: str):
    if not text:
        return [0.0] * 384
    return model.encode(text).tolist()


async def index_product(product_data: dict):
    text_to_vector = f"{product_data['title']} {product_data.get('description', '')}"
    vector = generate_embedding(text_to_vector)

    doc = {
        "id": product_data['id'],
        "title": product_data['title'],
        "description": product_data.get('description'),
        "price": product_data['price'],
        "category_id": product_data.get('category_id'),
        "vector": vector
    }

    await es.index(index=INDEX_NAME, id=product_data['id'], document=doc)


async def delete_product_from_index(product_id: int):
    await es.delete(index=INDEX_NAME, id=product_id, ignore=[404])