import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from models import Product, Category
from schemas import OutboxMessageDto, MessageType, ProductPayload, CategoryPayload
from search import index_product, delete_product_from_index


async def process_batch(messages: list[OutboxMessageDto], db: AsyncSession):
    for msg in messages:
        try:
            payload_dict = json.loads(msg.payload)

            if msg.type == MessageType.PRODUCT_CREATED or msg.type == MessageType.PRODUCT_UPDATED:
                await handle_product_upsert(payload_dict, db)

            elif msg.type == MessageType.PRODUCT_DELETED:
                await handle_product_delete(payload_dict, db)

            elif msg.type in [MessageType.CATEGORY_CREATED, MessageType.CATEGORY_UPDATED]:
                await handle_category_upsert(payload_dict, db)


        except Exception as e:
            print(f"Error processing message {msg.id}: {e}")


async def handle_product_upsert(data: dict, db: AsyncSession):
    prod_dto = ProductPayload(**data)

    stmt = select(Product).where(Product.id == prod_dto.id)
    result = await db.execute(stmt)
    existing_product = result.scalar_one_or_none()

    prod_model_data = {
        "id": prod_dto.id,
        "title": prod_dto.title,
        "description": prod_dto.description,
        "price": prod_dto.price,
        "in_stock": prod_dto.inStock,
        "category_id": prod_dto.categoryId,
        "subcategory_id": prod_dto.subcategoryId,
        "product_type_id": prod_dto.productTypeId
    }

    if existing_product:
        await db.execute(update(Product).where(Product.id == prod_dto.id).values(**prod_model_data))
    else:
        db.add(Product(**prod_model_data))

    await index_product({
        "id": prod_dto.id,
        "title": prod_dto.title,
        "description": prod_dto.description,
        "price": prod_dto.price,
        "category_id": prod_dto.categoryId
    })


async def handle_product_delete(data: dict, db: AsyncSession):
    p_id = data.get("id")
    await db.execute(delete(Product).where(Product.id == p_id))
    await delete_product_from_index(p_id)


async def handle_category_upsert(data: dict, db: AsyncSession):
    cat = CategoryPayload(**data)
    stmt = select(Category).where(Category.id == cat.id)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        await db.execute(update(Category).where(Category.id == cat.id).values(title=cat.title, image=cat.image))
    else:
        db.add(Category(id=cat.id, title=cat.title, image=cat.image))