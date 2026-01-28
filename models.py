from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, MetaData
from sqlalchemy.orm import declarative_base, relationship

metadata = MetaData(schema="search_schema")
Base = declarative_base(metadata=metadata)


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    image = Column(String, nullable=True)


class Subcategory(Base):
    __tablename__ = "subcategories"
    id = Column(Integer, primary_key=True)
    category_id = Column(Integer, ForeignKey("categories.id"))
    title = Column(String)


class ProductType(Base):
    __tablename__ = "product_types"
    id = Column(Integer, primary_key=True)
    subcategory_id = Column(Integer, ForeignKey("subcategories.id"))
    title = Column(String)


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    description = Column(String, nullable=True)
    price = Column(Float)
    in_stock = Column(Boolean)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    subcategory_id = Column(Integer, ForeignKey("subcategories.id"), nullable=True)
    product_type_id = Column(Integer, ForeignKey("product_types.id"), nullable=True)