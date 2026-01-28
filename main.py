import json
from contextlib import asynccontextmanager
from typing import List

from sqlalchemy import MetaData
from sqlalchemy.orm import declarative_base

from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker


from models import Base
from schemas import OutboxMessageDto
from processor import process_batch
from search import init_es_index, es, generate_embedding, INDEX_NAME

DATABASE_URL = "postgresql+asyncpg://postgres:password@search-db:5438/stroy1click"

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

metadata = MetaData(schema="search_schema")
Base = declarative_base(metadata=metadata)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Starting up: Creating tables and initializing ES index...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await init_es_index()

    yield

    print("🛑 Shutting down: Closing connections...")
    await engine.dispose()
    await es.close()


app = FastAPI(title="AI Search Service", lifespan=lifespan)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


import json
from enum import Enum
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete

from schemas import OutboxMessageDto
from models import Product, Category, Subcategory, ProductType
from search import init_es_index, index_product, delete_product_from_index

class OutboxPublishResult(str, Enum):
    PUBLISHED = "PUBLISHED"
    ALREADY_PROCESSED = "ALREADY_PROCESSED"


from search import init_es_index, index_product, delete_product_from_index

app = FastAPI()


class OutboxPublishResult(str, Enum):
    PUBLISHED = "PUBLISHED"
    ALREADY_PROCESSED = "ALREADY_PROCESSED"

async def sync_category(m_type: str, data: dict, db: AsyncSession):
    if m_type == "CATEGORY_DELETED":
        await db.execute(delete(Category).where(Category.id == data['id']))
    else:
        obj = Category(id=data['id'], title=data.get('title'))
        await db.merge(obj)

async def sync_subcategory(m_type: str, data: dict, db: AsyncSession):
    if m_type == "SUBCATEGORY_DELETED":
        await db.execute(delete(Subcategory).where(Subcategory.id == data['id']))
    else:
        obj = Subcategory(
            id=data['id'],
            title=data.get('title'),
            category_id=data.get('categoryId')
        )
        await db.merge(obj)

async def sync_product_type(m_type: str, data: dict, db: AsyncSession):
    if m_type == "PRODUCT_TYPE_DELETED":
        await db.execute(delete(ProductType).where(ProductType.id == data.get('id')))
    else:
        obj = ProductType(
            id=data.get('id'),
            title=data.get('title'),
            subcategory_id=data.get('subcategoryId')
        )
        await db.merge(obj)

async def sync_product_logic(m_type: str, data: dict, db: AsyncSession):
    if m_type == "PRODUCT_DELETED":
        await db.execute(delete(Product).where(Product.id == data.get('id')))
        await delete_product_from_index(data.get('id'))
    else:
        obj = Product(
            id=data.get('id'),
            title=data.get('title'),
            description=data.get('description'),
            price=data.get('price'),
            in_stock=data.get('inStock'),
            category_id=data.get('categoryId'),
            subcategory_id=data.get('subcategoryId'),
            product_type_id=data.get('productTypeId')
        )
        await db.merge(obj)
        await index_product(data)

from fastapi.responses import JSONResponse
import json

@app.post("/api/v1/search")
async def receive_event(message: OutboxMessageDto, db: AsyncSession = Depends(get_db)):
    try:
        payload_dict = json.loads(message.payload) if isinstance(message.payload, str) else message.payload

        m_type = message.type

        if m_type.startswith("CATEGORY_"):
            await sync_category(m_type, payload_dict, db)
        elif m_type.startswith("SUBCATEGORY_"):
            await sync_subcategory(m_type, payload_dict, db)
        elif m_type.startswith("PRODUCT_TYPE_"):
            await sync_product_type(m_type, payload_dict, db)
        elif m_type.startswith("PRODUCT_"):
            await sync_product_logic(m_type, payload_dict, db)

        await db.commit()

        return "PUBLISHED"

    except Exception as e:
        await db.rollback()
        print(f"❌ Ошибка обработки {message.type}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/search")
async def search_products(q: str):
    vector = generate_embedding(q)

    response = await es.search(
        index=INDEX_NAME,
        body={
            "knn": {
                "field": "vector",
                "query_vector": vector,
                "k": 10,
                "num_candidates": 100
            },
            "_source": ["id"]
        }
    )

    results = [hit["_source"]["id"] for hit in response["hits"]["hits"]]

    return results