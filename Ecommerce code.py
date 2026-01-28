# ecommerce_auth_inventory_reviews_orders.py
import uuid
import getpass

# ---------- Domain Models ----------

class Review:
    def __init__(self, customer_name, rating, comment=""):
        if rating < 1 or rating > 5:
            raise ValueError("Rating must be between 1 and 5")
        self.customer_name = customer_name
        self.rating = rating
        self.comment = comment

    def __str__(self):
        return f"{self.customer_name} rated {self.rating}/5: {self.comment}"


class Product:
    def __init__(self, name, price, stock, category="General", description=""):
        self.name = name
        self.price = float(price)
        self.stock = int(stock)
        self.category = category
        self.description = description
        self.reviews = []  # list[Review]

    def add_review(self, review: Review):
        self.reviews.append(review)

    def average_rating(self):
        if not self.reviews:
            return None
        return round(sum(r.rating for r in self.reviews) / len(self.reviews), 2)

    def __str__(self):
        rating = self.average_rating()
        rating_str = "No ratings yet" if rating is None else f"{rating}/5"
        stock_flag = "LOW" if self.stock <= 5 else "OK"
        return (f"{self.name} | ₹{self.price:.2f} "
                f"(Stock: {self.stock} [{stock_flag}], Category: {self.category}, Rating: {rating_str})")


class Cart:
    def __init__(self):
        self.items = {}  # Product -> qty

    def add_item(self, product: Product, qty=1):
        if qty <= 0:
            print("Quantity must be positive.")
            return
        self.items[product] = self.items.get(product, 0) + qty
        print(f"Added {qty} x {product.name} to cart.")

    def remove_item(self, product: Product, qty=1):
        if product not in self.items:
            print("Item not in cart.")
            return
        self.items[product] -= qty
        if self.items[product] <= 0:
            del self.items[product]
        print(f"Removed {qty} x {product.name} from cart.")

    def clear(self):
        self.items.clear()

    def is_empty(self):
        return len(self.items) == 0

    def calculate_total(self):
        return sum(p.price * qty for p, qty in self.items.items())

    def summary(self):
        lines = []
        for p, qty in self.items.items():
            lines.append(f"{p.name} x {qty} (₹{p.price:.2f} each) = ₹{p.price * qty:.2f}")
        lines.append(f"Total: ₹{self.calculate_total():.2f}")
        return "\n".join(lines)


class Order:
    def __init__(self, customer_name, items, total):
        # items: list of dicts {name, unit_price, qty, line_total}
        self.id = str(uuid.uuid4())[:8]
        self.customer_name = customer_name
        self.items = items
        self.total = total
        self.status = "Pending"  # Pending -> Shipped -> Delivered -> Cancelled

    def update_status(self, new_status):
        valid = {"Pending", "Shipped", "Delivered", "Cancelled"}
        if new_status not in valid:
            raise ValueError(f"Invalid status. Choose from {valid}")
        self.status = new_status

    def __str__(self):
        items_str = "; ".join([f"{i['name']} x{i['qty']}" for i in self.items])
        return f"Order {self.id} | {self.customer_name} | Items: [{items_str}] | Total: ₹{self.total:.2f} | Status: {self.status}"


class User:
    def __init__(self, username, password, role="customer"):
        self.username = username
        self.password = password  # For demo: plaintext (do NOT do this in real apps)
        self.role = role  # "admin" or "customer"
        self.cart = Cart()
        self.orders = []  # list[Order]

    def __str__(self):
        return f"{self.username} ({self.role})"


# ---------- Store / Services ----------

class EcommerceStore:
    def __init__(self):
        self.products = []       # list[Product]
        self.users = {}          # username -> User
        self.current_user = None # User or None

    # --- Auth & Roles ---
    def register_user(self, username, password, role="customer"):
        if username in self.users:
            print("Username already exists.")
            return False
        if role not in ("admin", "customer"):
            print("Role must be 'admin' or 'customer'.")
            return False
        self.users[username] = User(username, password, role)
        print(f"Registered {role}: {username}")
        return True

    def login(self, username, password):
        user = self.users.get(username)
        if not user or user.password != password:
            print("Invalid credentials.")
            return False
        self.current_user = user
        print(f"Logged in as {user}")
        return True

    def logout(self):
        if self.current_user:
            print(f"Logged out: {self.current_user.username}")
            self.current_user = None

    # --- Inventory Management ---
    def add_product(self, product: Product):
        self.products.append(product)
        print(f"Added product: {product.name}")

    def find_product_by_name(self, name):
        for p in self.products:
            if p.name.lower() == name.lower():
                return p
        return None

    def edit_product(self, name, price=None, stock=None, category=None, description=None):
        p = self.find_product_by_name(name)
        if not p:
            print("Product not found.")
            return False
        if price is not None: p.price = float(price)
        if stock is not None: p.stock = int(stock)
        if category is not None: p.category = category
        if description is not None: p.description = description
        print(f"Updated: {p}")
        return True

    def delete_product(self, name):
        p = self.find_product_by_name(name)
        if not p:
            print("Product not found.")
            return False
        self.products.remove(p)
        print(f"Deleted product: {name}")
        return True

    def low_stock_alerts(self, threshold=5):
        return [p for p in self.products if p.stock <= threshold]

    # --- Search ---
    def list_products(self):
        for p in self.products:
            print(p)

    def search_by_name(self, keyword):
        return [p for p in self.products if keyword.lower() in p.name.lower()]

    def search_by_category(self, category):
        return [p for p in self.products if p.category.lower() == category.lower()]

    def search_by_price_range(self, min_price, max_price):
        return [p for p in self.products if min_price <= p.price <= max_price]

    def search_by_stock(self, min_stock=1):
        return [p for p in self.products if p.stock >= min_stock]

    # --- Reviews & Ratings ---
    def add_review_to_product(self, product_name, rating, comment=""):
        if not self.current_user or self.current_user.role != "customer":
            print("Only logged-in customers can add reviews.")
            return False
        p = self.find_product_by_name(product_name)
        if not p:
            print("Product not found.")
            return False
        p.add_review(Review(self.current_user.username, rating, comment))
        print(f"Review added to {p.name}. Avg rating now: {p.average_rating() or 'No ratings'}")
        return True

    # --- Checkout & Detailed Orders ---
    def checkout_current_user(self):
        user = self.current_user
        if not user or user.role != "customer":
            print("Login as a customer to checkout.")
            return False
        cart = user.cart
        if cart.is_empty():
            print("Cart is empty.")
            return False

        # Validate inventory sufficiency first (atomic check)
        for p, qty in cart.items.items():
            if p.stock < qty:
                print(f"Insufficient stock for {p.name}. Required: {qty}, Available: {p.stock}")
                return False

        # Deduct stock and build detailed items list
        items_detail = []
        for p, qty in cart.items.items():
            p.stock -= qty
            items_detail.append({
                "name": p.name,
                "unit_price": p.price,
                "qty": qty,
                "line_total": p.price * qty
            })

        total = sum(i["line_total"] for i in items_detail)
        order = Order(user.username, items_detail, total)
        user.orders.append(order)
        cart.clear()
        print(f"Checkout successful. {order}")
        return True

    def update_order_status(self, customer_name, order_id, new_status):
        if not self.current_user or self.current_user.role != "admin":
            print("Only admin can update order statuses.")
            return False
        # Find customer
        cust = self.users.get(customer_name)
        if not cust:
            print("Customer not found.")
            return False
        for o in cust.orders:
            if o.id == order_id:
                try:
                    o.update_status(new_status)
                    print(f"Order {order_id} updated to {new_status}")
                    return True
                except ValueError as e:
                    print(e)
                    return False
        print("Order ID not found.")
        return False

    # --- Reports (optional helper) ---
    def sales_report(self):
        totals = []
        for u in self.users.values():
            if u.role == "customer":
                for o in u.orders:
                    totals.append(o.total)
        count = len(totals)
        revenue = sum(totals)
        best = None
        # best-selling by quantity across all orders
        product_counts = {}
        for u in self.users.values():
            if u.role == "customer":
                for o in u.orders:
                    for i in o.items:
                        product_counts[i["name"]] = product_counts.get(i["name"], 0) + i["qty"]
        if product_counts:
            best = max(product_counts.items(), key=lambda x: x[1])
        print(f"Orders: {count} | Revenue: ₹{revenue:.2f} | Best-selling: {best if best else 'N/A'}")


# ---------- Interactive Menu ----------

def print_customer_menu():
    print("\n=== Customer Menu ===")
    print("1. List all products")
    print("2. Search products (name/category/price/stock)")
    print("3. Add product to cart")
    print("4. View cart")
    print("5. Remove product from cart")
    print("6. Checkout")
    print("7. Add review & rating to product")
    print("8. View my orders")
    print("9. Logout")

def print_admin_menu():
    print("\n=== Admin Menu ===")
    print("1. List all products")
    print("2. Search products (name/category/price/stock)")
    print("3. Add product")
    print("4. Edit product")
    print("5. Delete product")
    print("6. Low stock alerts")
    print("7. Update order status")
    print("8. Sales report")
    print("9. Logout")

def bootstrap_sample_data(store: EcommerceStore):
    # Users
    store.register_user("admin", "admin123", role="admin")
    store.register_user("alice", "alice123", role="customer")
    store.register_user("bob", "bob123", role="customer")

    # Products
    store.add_product(Product("Wireless Mouse", 799.00, 25, "Electronics", "Ergonomic mouse"))
    store.add_product(Product("Mechanical Keyboard", 3499.00, 12, "Electronics", "RGB, Blue switches"))
    store.add_product(Product("Cotton T-Shirt", 499.00, 50, "Clothing", "100% cotton"))
    store.add_product(Product("USB-C Hub", 1199.00, 3, "Electronics", "4-in-1 hub"))
    store.add_product(Product("Noise-Cancelling Headphones", 5499.00, 7, "Electronics", "ANC, 30h battery"))

def run():
    store = EcommerceStore()
    bootstrap_sample_data(store)

    print("=== Welcome to the E-Commerce Console ===")
    while True:
        if not store.current_user:
            print("\n1) Login  2) Register  3) Exit")
            first = input("Choose: ").strip()
            if first == "1":
                u = input("Username: ").strip()
                p = getpass.getpass("Password: ")
                store.login(u, p)
            elif first == "2":
                u = input("New username: ").strip()
                p = getpass.getpass("New password: ")
                role = "customer"  # For safety, let console create customers only
                store.register_user(u, p, role=role)
            elif first == "3":
                print("Goodbye!")
                break
            else:
                print("Invalid choice.")
            continue

        # Role-specific menus
        if store.current_user.role == "customer":
            print_customer_menu()
            choice = input("Choose: ").strip()
            if choice == "1":
                store.list_products()

            elif choice == "2":
                print("Search Options: a) Name  b) Category  c) Price Range  d) Stock")
                opt = input("Choose search type: ").lower().strip()
                results = []
                if opt == "a":
                    keyword = input("Enter name keyword: ")
                    results = store.search_by_name(keyword)
                elif opt == "b":
                    category = input("Enter category: ")
                    results = store.search_by_category(category)
                elif opt == "c":
                    min_price = float(input("Min price: "))
                    max_price = float(input("Max price: "))
                    results = store.search_by_price_range(min_price, max_price)
                elif opt == "d":
                    min_stock = int(input("Min stock: "))
                    results = store.search_by_stock(min_stock)
                else:
                    print("Invalid search type.")
                for p in results: print(p)
                if not results: print("No products found.")

            elif choice == "3":
                pname = input("Product name to add: ")
                qty = int(input("Quantity: "))
                p = store.find_product_by_name(pname)
                if not p:
                    print("Product not found.")
                else:
                    store.current_user.cart.add_item(p, qty)

            elif choice == "4":
                print(store.current_user.cart.summary() if not store.current_user.cart.is_empty() else "Cart is empty.")

            elif choice == "5":
                pname = input("Product name to remove: ")
                qty = int(input("Quantity to remove: "))
                p = store.find_product_by_name(pname)
                if not p:
                    print("Product not found.")
                else:
                    store.current_user.cart.remove_item(p, qty)

            elif choice == "6":
                store.checkout_current_user()

            elif choice == "7":
                pname = input("Product to review: ")
                try:
                    rating = int(input("Rating (1-5): "))
                except ValueError:
                    print("Rating must be a number 1-5.")
                    continue
                comment = input("Comment: ")
                store.add_review_to_product(pname, rating, comment)

            elif choice == "8":
                orders = store.current_user.orders
                if not orders:
                    print("No orders yet.")
                else:
                    for o in orders:
                        print(o)

            elif choice == "9":
                store.logout()

            else:
                print("Invalid choice.")

        else:  # admin
            print_admin_menu()
            choice = input("Choose: ").strip()
            if choice == "1":
                store.list_products()

            elif choice == "2":
                print("Search Options: a) Name  b) Category  c) Price Range  d) Stock")
                opt = input("Choose search type: ").lower().strip()
                results = []
                if opt == "a":
                    keyword = input("Enter name keyword: ")
                    results = store.search_by_name(keyword)
                elif opt == "b":
                    category = input("Enter category: ")
                    results = store.search_by_category(category)
                elif opt == "c":
                    min_price = float(input("Min price: "))
                    max_price = float(input("Max price: "))
                    results = store.search_by_price_range(min_price, max_price)
                elif opt == "d":
                    min_stock = int(input("Min stock: "))
                    results = store.search_by_stock(min_stock)
                else:
                    print("Invalid search type.")
                for p in results: print(p)
                if not results: print("No products found.")

            elif choice == "3":
                name = input("Name: ")
                price = float(input("Price: "))
                stock = int(input("Stock: "))
                category = input("Category: ")
                description = input("Description: ")
                store.add_product(Product(name, price, stock, category, description))

            elif choice == "4":
                name = input("Product to edit: ")
                price_in = input("New price (blank to skip): ").strip()
                stock_in = input("New stock (blank to skip): ").strip()
                category_in = input("New category (blank to skip): ").strip()
                desc_in = input("New description (blank to skip): ").strip()
                price = float(price_in) if price_in else None
                stock = int(stock_in) if stock_in else None
                category = category_in if category_in else None
                description = desc_in if desc_in else None
                store.edit_product(name, price, stock, category, description)

            elif choice == "5":
                name = input("Product to delete: ")
                store.delete_product(name)

            elif choice == "6":
                threshold = int(input("Low-stock threshold (default 5): ") or "5")
                lows = store.low_stock_alerts(threshold)
                if not lows:
                    print("No low stock products.")
                else:
                    for p in lows:
                        print(f"LOW: {p.name} (Stock {p.stock})")

            elif choice == "7":
                customer_name = input("Customer name: ")
                order_id = input("Order ID: ")
                new_status = input("New status (Pending/Shipped/Delivered/Cancelled): ")
                store.update_order_status(customer_name, order_id, new_status)

            elif choice == "8":
                store.sales_report()

            elif choice == "9":
                store.logout()

            else:
                print("Invalid choice.")


if __name__ == "__main__":
    run()