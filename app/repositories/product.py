from sqlmodel import Session, select, update
from app.models.product import Products, ProductsMoviments
from app.schemas.product import ProductCreate, ProductUpdate, ProductMovimentCreate

class ProductRepo:
    def __init__(self, session: Session):
        self.session = session

    def list_products(self):
        return self.session.exec(select(Products)).all()

    def list_product(self, product_id: int) -> Products | None:
        product = self.session.get(Products, product_id)
        if not product:
            return None
        return product

    def create_product(self, product: ProductCreate) -> Products:
        product_c = Products.model_validate(product)
        self.session.add(product_c)
        self.session.commit()
        self.session.refresh(product_c)
        return product_c

    def update_product(self, product: ProductUpdate, product_id: int) -> Products | None:
        product_s = self.session.get(Products, product_id)
        if not product_s:
            return None

        product_data = product.model_dump()
        product_s.sqlmodel_update(product_data)

        self.session.add(product_s)
        self.session.commit()
        self.session.refresh(product_s)
        return product_s

    def delete_product(self, product_id: int) -> bool | None:
        product = self.session.get(Products, product_id)
        if not product:
            return None

        self.session.delete(product)
        self.session.commit()
        return {"ok": True}

    def update_product_stock(self, product_id: int, stock: int) -> Products | None:
        product = self.session.get(Products, product_id)
        if not product:
            return None

        product_u = self.session.exec(update(product).values(stock=stock))
        self.session.add(product_u)
        self.session.commit()
        self.session.refresh(product_u)

    def add_product_movement(self, product: ProductMovimentCreate, product_id: int) -> ProductsMoviments | None:
        product_s = self.session.get(Products, product_id)

        if not product_s:
            return None

        if product.movement_type == "entry":
            product_s.stock += product.quantity
        elif product.movement_type == "exit":
            if product_s.stock < product.quantity:
                raise ValueError("Insufficient stock")
            product_s.stock -= product.quantity

        new_movement = ProductsMoviments(
            product_id=product_id,
            **product.model_dump()
        )

        self.session.add(new_movement)
        self.session.add(product_s)
        self.session.commit()
        self.session.refresh(new_movement)

        return new_movement

    def list_product_movements(self, product_id:int) -> list[ProductsMoviments]:
        statement = select(ProductsMoviments).where(ProductsMoviments.product_id == product_id)

        return list(self.session.exec(statement).all())

    def patch_qtd(self, product_id: int,  qtd: int) -> Products | None:
        
        if qtd < 0:
                    raise ValueError("Zero value error")
        
        product = self.session.get(Products, product_id)
        if not product:
            return None
        
        dif = qtd - product.stock
        product.stock = qtd

        self.session.add(product)

        if dif != 0:
            new_movement = ProductsMoviments(
                product_id=product_id,
                movement_type="entry" if dif > 0 else "exit",
                quantity=abs(dif),
                reason="Manual stock adjust (PATCH)"
            )
            self.session.add(new_movement)

        self.session.commit()
        self.session.refresh(product)
        return product


