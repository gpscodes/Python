import csv
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

app = FastAPI(title="Electronics Store Inventory API")

CSV_FILE = "inventory.csv"
CSV_HEADERS = [
    "product_id",
    "product_name",
    "category",
    "unit_price",
    "quantity",
    "reorder_level",
]


# ==========================================
# Pydantic Models & Business Rule Validation
# ==========================================

def validate_two_decimals(value: float) -> float:
    if round(value, 2) != value:
        raise ValueError("unit_price may have at most two decimal places")
    return value


class ProductBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    product_name: str = Field(min_length=1, max_length=150)
    category: str = Field(min_length=1, max_length=100)
    unit_price: float = Field(gt=0)
    quantity: int = Field(ge=0)
    reorder_level: int = Field(ge=0)

    @field_validator("unit_price")
    @classmethod
    def check_price_decimals(cls, v: float) -> float:
        return validate_two_decimals(v)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(ProductBase):
    pass


class ProductPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    product_name: str | None = Field(default=None, min_length=1, max_length=150)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    unit_price: float | None = Field(default=None, gt=0)
    quantity: int | None = Field(default=None, ge=0)
    reorder_level: int | None = Field(default=None, ge=0)

    @field_validator("unit_price")
    @classmethod
    def check_price_decimals(cls, v: float | None) -> float | None:
        if v is not None:
            return validate_two_decimals(v)
        return v


class ProductOut(BaseModel):
    product_id: int
    product_name: str
    category: str
    unit_price: float
    quantity: int
    reorder_level: int


class StockAdjustmentRequest(BaseModel):
    quantity: int = Field(gt=0, description="Must be a positive integer")


class SaleResponse(BaseModel):
    product_id: int
    sold_quantity: int
    remaining_quantity: int
    total_amount: float


class RestockResponse(BaseModel):
    product_id: int
    added_quantity: int
    new_quantity: int


class ProductFilterParams(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category: str | None = Field(default=None, min_length=1)
    low_stock: bool | None = None

def read_csv() -> list[dict]:
    products: list[dict] = []
    with open(CSV_FILE, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row:
                continue
            price = float(row["unit_price"])
            products.append(
                {
                    "product_id": int(row["product_id"]),
                    "product_name": row["product_name"],
                    "category": row["category"],
                    "unit_price": int(price) if price.is_integer() else round(price, 2),
                    "quantity": int(row["quantity"]),
                    "reorder_level": int(row["reorder_level"]),
                }
            )
    return products


def write_csv(products: list[dict]) -> None:
    with open(CSV_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        for item in products:
            price = float(item["unit_price"])
            formatted_price = int(price) if price.is_integer() else round(price, 2)
            writer.writerow(
                {
                    "product_id": int(item["product_id"]),
                    "product_name": item["product_name"],
                    "category": item["category"],
                    "unit_price": formatted_price,
                    "quantity": int(item["quantity"]),
                    "reorder_level": int(item["reorder_level"]),
                }
            )


def generate_next_product_id(products: list[dict]) -> int:
    if not products:
        return 201
    return max(p["product_id"] for p in products) + 1


def find_product_index(products: list[dict], product_id: int) -> int:
    for index, product in enumerate(products):
        if product["product_id"] == product_id:
            return index
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Product with ID {product_id} not found.",
    )


def ensure_unique_product_name(
    products: list[dict], product_name: str, exclude_id: int | None = None
) -> None:
    target = product_name.strip().lower()
    for product in products:
        if exclude_id is not None and product["product_id"] == exclude_id:
            continue
        if product["product_name"].strip().lower() == target:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Product '{product_name}' already exists.",
            )

# 1. GET /products
@app.get("/products", response_model=list[ProductOut], status_code=status.HTTP_200_OK)
def get_products(filters: Annotated[ProductFilterParams, Query()]):
    products = read_csv()

    if filters.category is not None:
        cat_lower = filters.category.lower()
        products = [p for p in products if p["category"].lower() == cat_lower]

    if filters.low_stock is not None:
        if filters.low_stock:
            products = [p for p in products if p["quantity"] <= p["reorder_level"]]
        else:
            products = [p for p in products if p["quantity"] > p["reorder_level"]]

    return products


# 2. GET /products/{product_id}
@app.get("/products/{product_id}", response_model=ProductOut, status_code=status.HTTP_200_OK)
def get_product(product_id: int):
    products = read_csv()
    index = find_product_index(products, product_id)
    return products[index]


# 3. POST /products
@app.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate):
    products = read_csv()
    ensure_unique_product_name(products, payload.product_name)

    new_product = ProductOut(
        product_id=generate_next_product_id(products),
        product_name=payload.product_name,
        category=payload.category,
        unit_price=payload.unit_price,
        quantity=payload.quantity,
        reorder_level=payload.reorder_level,
    )

    record = new_product.model_dump()
    products.append(record)
    write_csv(products)
    return record


# 4. PUT /products/{product_id}
@app.put("/products/{product_id}", response_model=ProductOut, status_code=status.HTTP_200_OK)
def replace_product(product_id: int, payload: ProductUpdate):
    products = read_csv()
    index = find_product_index(products, product_id)
    ensure_unique_product_name(products, payload.product_name, exclude_id=product_id)

    updated_product = ProductOut(
        product_id=product_id,
        product_name=payload.product_name,
        category=payload.category,
        unit_price=payload.unit_price,
        quantity=payload.quantity,
        reorder_level=payload.reorder_level,
    )

    record = updated_product.model_dump()
    products[index] = record
    write_csv(products)
    return record


# 5. PATCH /products/{product_id}
@app.patch("/products/{product_id}", response_model=ProductOut, status_code=status.HTTP_200_OK)
def partial_update_product(product_id: int, payload: ProductPatch):
    products = read_csv()
    index = find_product_index(products, product_id)

    updates = payload.model_dump(exclude_unset=True)

    # Reject explicit null values on non-nullable fields
    if any(value is None for value in updates.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Supplied fields cannot be null.",
        )

    if "product_name" in updates:
        ensure_unique_product_name(products, updates["product_name"], exclude_id=product_id)

    merged_data = {**products[index], **updates}
    validated_product = ProductOut(**merged_data)

    record = validated_product.model_dump()
    products[index] = record
    write_csv(products)
    return record


# 6. DELETE /products/{product_id}
@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int):
    products = read_csv()
    index = find_product_index(products, product_id)

    if products[index]["quantity"] != 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot delete product {product_id}: "f"{products[index]['quantity']} units still in stock."),
        )
    products.pop(index)
    write_csv(products)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/products/{product_id}/sell",
    response_model=SaleResponse,
    status_code=status.HTTP_200_OK,
)
def sell_product(product_id: int, payload: StockAdjustmentRequest):
    products = read_csv()

    # Find product (404 if missing)
    product = next((p for p in products if p["product_id"] == product_id), None)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found.",
        )

    # Check sufficient stock (409 Conflict without modifying CSV)
    if payload.quantity > product["quantity"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Insufficient stock for '{product['product_name']}'. "
                f"Requested: {payload.quantity}, Available: {product['quantity']}."
            ),
        )

    # Subtract sold quantity, calculate total, and persist
    product["quantity"] -= payload.quantity
    total_amount = round(payload.quantity * product["unit_price"], 2)

    write_csv(products)

    return SaleResponse(
        product_id=product_id,
        sold_quantity=payload.quantity,
        remaining_quantity=product["quantity"],
        total_amount=total_amount,
    )


@app.post(
    "/products/{product_id}/restock",
    response_model=RestockResponse,
    status_code=status.HTTP_200_OK,
)
def restock_product(product_id: int, payload: StockAdjustmentRequest):
    products = read_csv()

    # Find product (404 if missing)
    product = next((p for p in products if p["product_id"] == product_id), None)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found.",
        )

    # Add quantity to existing stock (never overwrite) and persist
    product["quantity"] += payload.quantity

    write_csv(products)

    return RestockResponse(
        product_id=product_id,
        added_quantity=payload.quantity,
        new_quantity=product["quantity"],
    )