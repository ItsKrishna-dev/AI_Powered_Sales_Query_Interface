import sqlite3
import random
from datetime import datetime, timedelta
from faker import Faker

def create_optimized_database():
    fake = Faker()
    conn = sqlite3.connect('sales.db')
    cursor = conn.cursor()
    # Enable foreign key constraints
    cursor.execute('PRAGMA foreign_keys = ON')

    # Drop existing tables (removed unnecessary tables)
    tables_to_drop = ['order_items', 'orders', 'products', 'customers', 'categories']

    for table in tables_to_drop:
        cursor.execute(f'DROP TABLE IF EXISTS {table}')

    # 1. CATEGORIES TABLE
    cursor.execute('''
                   CREATE TABLE categories
                   (
                       category_id        INTEGER PRIMARY KEY,
                       category_name      TEXT NOT NULL UNIQUE,
                       parent_category_id INTEGER,
                       description        TEXT,
                       commission_rate    REAL    DEFAULT 0.05,
                       is_active          BOOLEAN DEFAULT 1,
                       created_date       DATE    DEFAULT CURRENT_DATE,
                       FOREIGN KEY (parent_category_id) REFERENCES categories (category_id)
                   )
                   ''')

    # 2. PRODUCTS TABLE
    cursor.execute('''
                   CREATE TABLE products
                   (
                       product_id      INTEGER PRIMARY KEY,
                       product_name    TEXT        NOT NULL,
                       sku             TEXT UNIQUE NOT NULL,
                       category_id     INTEGER     NOT NULL,
                       cost_price      REAL        NOT NULL,
                       selling_price   REAL        NOT NULL,
                       mrp             REAL        NOT NULL,
                       brand           TEXT,
                       weight_kg       REAL    DEFAULT 0,
                       dimensions      TEXT,
                       description     TEXT,
                       min_stock_level INTEGER DEFAULT 10,
                       max_stock_level INTEGER DEFAULT 100,
                       is_active       BOOLEAN DEFAULT 1,
                       launch_date     DATE    DEFAULT CURRENT_DATE,
                       warranty_months INTEGER DEFAULT 12,
                       FOREIGN KEY (category_id) REFERENCES categories (category_id)
                   )
                   ''')

    # 3. CUSTOMERS TABLE
    cursor.execute('''
                   CREATE TABLE customers
                   (
                       customer_id          INTEGER PRIMARY KEY,
                       first_name           TEXT        NOT NULL,
                       last_name            TEXT        NOT NULL,
                       email                TEXT UNIQUE NOT NULL,
                       phone                TEXT,
                       date_of_birth        DATE,
                       gender               TEXT CHECK (gender IN ('Male', 'Female', 'Other')),
                       customer_type        TEXT    DEFAULT 'Regular' CHECK (customer_type IN ('Regular', 'Premium', 'VIP', 'Corporate')),
                       city                 TEXT,
                       state                TEXT,
                       country              TEXT    DEFAULT 'India',
                       registration_date    DATE    DEFAULT CURRENT_DATE,
                       last_login_date      DATE,
                       total_lifetime_value REAL    DEFAULT 0,
                       loyalty_points       INTEGER DEFAULT 0,
                       is_active            BOOLEAN DEFAULT 1
                   )
                   ''')

    # 4. ORDERS TABLE
    cursor.execute('''
                   CREATE TABLE orders
                   (
                       order_id               INTEGER PRIMARY KEY,
                       order_number           TEXT UNIQUE NOT NULL,
                       customer_id            INTEGER     NOT NULL,
                       order_date             DATETIME    NOT NULL,
                       order_status           TEXT     DEFAULT 'Pending' CHECK (order_status IN
                                                                                ('Pending', 'Confirmed', 'Processing',
                                                                                 'Shipped', 'Delivered', 'Cancelled',
                                                                                 'Returned')),
                       payment_method         TEXT     DEFAULT 'Credit Card',
                       payment_status         TEXT     DEFAULT 'Pending' CHECK (payment_status IN ('Pending', 'Paid', 'Failed', 'Refunded')),
                       subtotal               REAL        NOT NULL,
                       tax_amount             REAL     DEFAULT 0,
                       discount_amount        REAL     DEFAULT 0,
                       shipping_cost          REAL     DEFAULT 0,
                       total_amount           REAL        NOT NULL,
                       expected_delivery_date DATE,
                       actual_delivery_date   DATE,
                       notes                  TEXT,
                       created_at             DATETIME DEFAULT CURRENT_TIMESTAMP,
                       updated_at             DATETIME DEFAULT CURRENT_TIMESTAMP,
                       FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
                   )
                   ''')

    # 5. ORDER_ITEMS TABLE
    cursor.execute('''
                   CREATE TABLE order_items
                   (
                       order_item_id    INTEGER PRIMARY KEY,
                       order_id         INTEGER NOT NULL,
                       product_id       INTEGER NOT NULL,
                       quantity         INTEGER NOT NULL,
                       unit_price       REAL    NOT NULL,
                       discount_percent REAL DEFAULT 0,
                       line_total       REAL    NOT NULL,
                       FOREIGN KEY (order_id) REFERENCES orders (order_id),
                       FOREIGN KEY (product_id) REFERENCES products (product_id)
                   )
                   ''')

    print("Creating optimized indexes for better query performance...")
    # CREATE STRATEGIC INDEXES FOR QUERY OPTIMIZATION (simplified)
    indexes = [
        # Customer indexes
        'CREATE INDEX idx_customers_email ON customers(email)',
        'CREATE INDEX idx_customers_type ON customers(customer_type)',
        'CREATE INDEX idx_customers_registration ON customers(registration_date)',

        # Product indexes
        'CREATE INDEX idx_products_category ON products(category_id)',
        'CREATE INDEX idx_products_sku ON products(sku)',
        'CREATE INDEX idx_products_brand ON products(brand)',
        'CREATE INDEX idx_products_price ON products(selling_price)',
        'CREATE INDEX idx_products_active ON products(is_active)',

        # Order indexes
        'CREATE INDEX idx_orders_customer ON orders(customer_id)',
        'CREATE INDEX idx_orders_date ON orders(order_date)',
        'CREATE INDEX idx_orders_status ON orders(order_status)',
        'CREATE INDEX idx_orders_payment ON orders(payment_status)',
        'CREATE INDEX idx_orders_total ON orders(total_amount)',
        'CREATE INDEX idx_orders_number ON orders(order_number)',

        # Order items indexes
        'CREATE INDEX idx_order_items_order ON order_items(order_id)',
        'CREATE INDEX idx_order_items_product ON order_items(product_id)',

        # Composite indexes for common queries
        'CREATE INDEX idx_orders_customer_date ON orders(customer_id, order_date)',
        'CREATE INDEX idx_orders_date_status ON orders(order_date, order_status)',
        'CREATE INDEX idx_products_category_active ON products(category_id, is_active)'
    ]

    for index in indexes:
        cursor.execute(index)

    print("Inserting categories with hierarchy...")
    categories_data = [
        (1, 'Electronics', None, 'Electronic devices and gadgets', 0.08, 1, '2024-01-01'),
        (2, 'Home & Kitchen', None, 'Home appliances and kitchen items', 0.06, 1, '2024-01-01'),
        (3, 'Fashion', None, 'Clothing and accessories', 0.12, 1, '2024-01-01'),
        (4, 'Sports & Fitness', None, 'Sports equipment and fitness gear', 0.10, 1, '2024-01-01'),
        (5, 'Books & Education', None, 'Books and educational materials', 0.05, 1, '2024-01-01'),
        (6, 'Health & Beauty', None, 'Health and beauty products', 0.15, 1, '2024-01-01'),
        (7, 'Automotive', None, 'Car accessories and automotive products', 0.08, 1, '2024-01-01'),
        (8, 'Gaming', None, 'Gaming consoles and accessories', 0.10, 1, '2024-01-01'),

        # Sub-categories
        (9, 'Smartphones', 1, 'Mobile phones and accessories', 0.08, 1, '2024-01-01'),
        (10, 'Laptops', 1, 'Laptops and computer accessories', 0.08, 1, '2024-01-01'),
        (11, 'Kitchen Appliances', 2, 'Kitchen gadgets and appliances', 0.06, 1, '2024-01-01'),
        (12, 'Mens Fashion', 3, 'Mens clothing and accessories', 0.12, 1, '2024-01-01'),
        (13, 'Womens Fashion', 3, 'Womens clothing and accessories', 0.12, 1, '2024-01-01'),
        (14, 'Fitness Equipment', 4, 'Exercise and fitness equipment', 0.10, 1, '2024-01-01'),
        (15, 'Console Games', 8, 'Video games and console accessories', 0.10, 1, '2024-01-01')
    ]
    cursor.executemany('INSERT INTO categories VALUES (?, ?, ?, ?, ?, ?, ?)', categories_data)

    print("Inserting enhanced products catalog...")
    products_data = [
        # Electronics - Smartphones (Category 9)
        (1, 'iPhone 15 Pro Max', 'APPL-IP15PM-256', 9, 95000, 134900, 139900, 'Apple', 0.221, '159.9×76.7×8.25mm',
         'Latest iPhone with A17 Pro chip', 5, 50, 1, '2024-09-15', 12),
        (2, 'Samsung Galaxy S24 Ultra', 'SAMS-GS24U-512', 9, 88000, 124999, 129999, 'Samsung', 0.232,
         '162.3×79×8.6mm', 'Premium Android flagship', 5, 45, 1, '2024-01-20', 12),
        (3, 'OnePlus 12', 'ONEP-OP12-256', 9, 45000, 64999, 69999, 'OnePlus', 0.220, '164.3×75.8×9.15mm',
         'Flagship killer smartphone', 10, 60, 1, '2024-02-15', 12),
        (4, 'Google Pixel 8 Pro', 'GOOG-PX8P-128', 9, 55000, 84999, 89999, 'Google', 0.213, '162.6×76.5×8.8mm',
         'AI-powered photography', 8, 40, 1, '2024-03-10', 12),
        (5, 'Xiaomi 14 Ultra', 'XIAO-X14U-512', 9, 60000, 89999, 94999, 'Xiaomi', 0.224, '161.4×75.3×9.2mm',
         'Photography flagship', 12, 55, 1, '2024-04-01', 12),

        # Electronics - Laptops (Category 10)
        (6, 'MacBook Air M3', 'APPL-MBA-M3-256', 10, 85000, 114900, 119900, 'Apple', 1.24, '304×212×11.3mm',
         '13-inch laptop with M3 chip', 3, 30, 1, '2024-03-10', 12),
        (7, 'Dell XPS 13 Plus', 'DELL-XPS13P-512', 10, 65000, 89999, 94999, 'Dell', 1.26, '295.3×199.04×15.28mm',
         'Premium ultrabook', 5, 25, 1, '2024-02-05', 24),
        (8, 'HP Spectre x360', 'HP-SPX360-1TB', 10, 70000, 99999, 104999, 'HP', 1.34, '298×220×16.9mm',
         'Convertible laptop', 4, 20, 1, '2024-01-25', 24),
        (9, 'Lenovo ThinkPad X1', 'LENO-TPX1-512', 10, 75000, 109999, 114999, 'Lenovo', 1.12, '315×222×14.8mm',
         'Business laptop', 6, 35, 1, '2024-02-20', 36),
        (10, 'ASUS ZenBook Pro', 'ASUS-ZBP-1TB', 10, 80000, 119999, 124999, 'ASUS', 1.65, '355×251×18.9mm',
         'Creator laptop', 3, 15, 1, '2024-03-15', 24),

        # Kitchen Appliances (Category 11)
        (11, 'Instant Pot Duo Plus', 'INST-IPD-7L', 11, 6000, 8999, 9999, 'Instant Pot', 5.7, '325×318×318mm',
         '9-in-1 pressure cooker', 15, 80, 1, '2024-01-12', 24),
        (12, 'Philips Air Fryer XXL', 'PHIL-AFXXL-7L', 11, 11000, 15999, 17999, 'Philips', 7.8, '430×315×300mm',
         'Large capacity air fryer', 10, 65, 1, '2024-02-08', 24),
        (13, 'Breville Barista Express', 'BREV-BE870-ESP', 11, 32000, 45999, 49999, 'Breville', 13.1,
         '330×310×400mm', 'Espresso machine with grinder', 5, 25, 1, '2024-01-20', 24),
        (14, 'KitchenAid Stand Mixer', 'KAID-KSM-5L', 11, 24000, 32999, 36999, 'KitchenAid', 10.9, '356×221×406mm',
         'Professional stand mixer', 8, 40, 1, '2024-03-01', 12),
        (15, 'Vitamix A3500', 'VITA-A3500-BLD', 11, 40000, 54999, 59999, 'Vitamix', 5.6, '279×229×432mm',
         'High-performance blender', 4, 20, 1, '2024-03-05', 84),

        # Fashion - Mens (Category 12)
        (16, 'Levis 501 Original Jeans', 'LEVI-501-32W', 12, 3200, 4999, 5499, 'Levis', 0.6, 'Various sizes',
         'Classic straight fit jeans', 25, 200, 1, '2024-01-18', 0),
        (17, 'Nike Air Force 1', 'NIKE-AF1-WHT-10', 12, 6000, 8995, 9995, 'Nike', 1.1, 'Size 10 US',
         'Classic white sneakers', 20, 150, 1, '2024-02-10', 6),
        (18, 'Adidas Ultraboost 22', 'ADID-UB22-BLK-9', 12, 8000, 12999, 14999, 'Adidas', 0.34, 'Size 9 US',
         'Running shoes', 15, 120, 1, '2024-01-30', 6),
        (19, 'Tommy Hilfiger Polo', 'TOMH-POLO-L-BLU', 12, 2500, 3999, 4499, 'Tommy Hilfiger', 0.25, 'Large',
         'Cotton polo shirt', 30, 180, 1, '2024-02-15', 0),
        (20, 'Ray-Ban Aviator', 'RAYB-AVI-GLD', 12, 8000, 12999, 14999, 'Ray-Ban', 0.03, '58mm lens',
         'Classic aviator sunglasses', 12, 75, 1, '2024-01-25', 24),

        # Gaming (Category 15)
        (21, 'PlayStation 5', 'SONY-PS5-825GB', 15, 42000, 54990, 59990, 'Sony', 4.5, '390×104×260mm',
         '4K gaming console', 2, 35, 1, '2024-01-05', 12),
        (22, 'Xbox Series X', 'MSFT-XSX-1TB', 15, 40000, 52990, 57990, 'Microsoft', 4.45, '301×151×151mm',
         'Next-gen Xbox console', 3, 30, 1, '2024-01-08', 12),
        (23, 'Nintendo Switch OLED', 'NINT-NSW-OLED', 15, 28000, 37980, 39980, 'Nintendo', 0.42, '242×102×28.4mm',
         'Portable gaming console', 8, 60, 1, '2024-03-15', 12),
        (24, 'Razer DeathAdder V3 Pro', 'RAZR-DAV3P-BLK', 15, 10000, 13999, 15999, 'Razer', 0.088, '128×68×43mm',
         'Wireless gaming mouse', 15, 75, 1, '2024-02-18', 24),
        (25, 'SteelSeries Arctis 7P+', 'STLS-A7P-BLK', 15, 12000, 16999, 18999, 'SteelSeries', 0.35, '200×180×100mm',
         'Wireless gaming headset', 10, 65, 1, '2024-01-26', 24),

        # Health & Beauty (Category 6)
        (26, 'Dyson Supersonic Hair Dryer', 'DYSO-SSH-PNK', 6, 28000, 37900, 39900, 'Dyson', 0.659, '245×78×97mm',
         'Professional hair dryer', 5, 25, 1, '2024-02-05', 24),
        (27, 'Oral-B iO Series 9', 'ORAB-IO9-WHT', 6, 18000, 24999, 27999, 'Oral-B', 0.132, '29×34×241mm',
         'AI-powered toothbrush', 8, 40, 1, '2024-01-22', 24),
        (28, 'Fitbit Charge 6', 'FITB-CHG6-BLK', 6, 14000, 19999, 21999, 'Fitbit', 0.029, '37×23×11mm',
         'Advanced fitness tracker', 12, 60, 1, '2024-02-12', 12),
        (29, 'Philips Norelco 9000', 'PHIL-NOR9-SLV', 6, 15000, 21999, 24999, 'Philips', 0.185, '61×61×165mm',
         'Electric shaver', 10, 45, 1, '2024-01-15', 24),
        (30, 'LOreal Paris Serum', 'LORE-SER-30ML', 6, 800, 1299, 1499, 'LOreal', 0.03, '30ml bottle',
         'Anti-aging serum', 50, 300, 1, '2024-02-20', 0)
    ]

    cursor.executemany('INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', products_data)

    # Generate customers with better segmentation
    customers_data = []
    indian_cities = ['Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata', 'Hyderabad', 'Pune', 'Ahmedabad', 'Jaipur',
                     'Lucknow']

    for i in range(1, 1001):  # 1000 customers
        first_name = fake.first_name()
        last_name = fake.last_name()
        email = f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}@{fake.free_email_domain()}"
        phone = f"+91{random.randint(7000000000, 9999999999)}"
        dob = fake.date_between(start_date='-65y', end_date='-18y')
        gender = random.choice(['Male', 'Female', 'Other'])
        customer_type = random.choices(['Regular', 'Premium', 'VIP', 'Corporate'], weights=[60, 25, 10, 5])[0]
        city = random.choice(indian_cities)
        state = random.choice(['Maharashtra', 'Delhi', 'Karnataka', 'Tamil Nadu', 'West Bengal'])
        reg_date = fake.date_between(start_date='-3y', end_date='today')
        last_login = fake.date_between(start_date=reg_date, end_date='today')

        # Calculate lifetime value based on customer type
        if customer_type == 'VIP':
            ltv = random.uniform(50000, 200000)
            loyalty_points = random.randint(5000, 20000)
        elif customer_type == 'Premium':
            ltv = random.uniform(20000, 80000)
            loyalty_points = random.randint(2000, 8000)
        elif customer_type == 'Corporate':
            ltv = random.uniform(100000, 500000)
            loyalty_points = random.randint(10000, 50000)
        else:
            ltv = random.uniform(1000, 25000)
            loyalty_points = random.randint(100, 2500)

        customers_data.append((
            i, first_name, last_name, email, phone, dob, gender, customer_type,
            city, state, 'India', reg_date, last_login, round(ltv, 2), loyalty_points, 1
        ))

    cursor.executemany('INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', customers_data)

    # Generate orders with realistic patterns
    start_date = datetime(2024, 1, 1)  # Fixed date range
    end_date = datetime(2025, 6, 10)   # Current date
    payment_methods = ['Credit Card', 'Debit Card', 'UPI', 'Net Banking', 'Cash on Delivery', 'Digital Wallet']

    orders_data = []
    order_items_data = []

    order_count = 0
    target_orders = 3000  # Target number of orders

    while order_count < target_orders:
        order_id = order_count + 1
        customer_id = random.randint(1, 1000)

        # Generate realistic order dates
        days_from_start = random.randint(0, (end_date - start_date).days)
        order_date = start_date + timedelta(days=days_from_start)

        is_festival_season = order_date.month in [10, 11, 12, 3, 4]

        order_number = f"ORD-{order_date.year}-{order_id:06d}"

        # Order status based on date
        if order_date < datetime.now() - timedelta(days=30):
            order_status = random.choices(['Delivered', 'Cancelled', 'Returned'], weights=[85, 10, 5])[0]
        elif order_date < datetime.now() - timedelta(days=7):
            order_status = random.choices(['Delivered', 'Shipped', 'Cancelled'], weights=[70, 25, 5])[0]
        else:
            order_status = random.choices(['Processing', 'Confirmed', 'Shipped', 'Delivered'], weights=[40, 30, 20, 10])[0]

        payment_method = random.choice(payment_methods)
        payment_status = 'Paid' if order_status != 'Cancelled' else random.choice(['Failed', 'Refunded'])

        # Generate order items
        num_items = random.choices([1, 2, 3, 4], weights=[50, 30, 15, 5])[0]
        selected_products = random.sample(range(1, 31), min(num_items, 30))

        subtotal = 0
        for item_seq, product_id in enumerate(selected_products, 1):
            cursor.execute('SELECT selling_price FROM products WHERE product_id = ?', (product_id,))
            result = cursor.fetchone()
            if not result:
                continue

            unit_price = result[0]
            quantity = random.choices([1, 2, 3], weights=[70, 25, 5])[0]
            discount_percent = random.choices([0, 5, 10, 15, 20], weights=[50, 25, 15, 7, 3])[0]
            line_total = unit_price * quantity * (1 - discount_percent / 100)
            subtotal += line_total

            order_items_data.append((
                len(order_items_data) + 1,
                order_id,
                product_id,
                quantity,
                unit_price,
                discount_percent,
                round(line_total, 2)
            ))

        # Calculate final totals
        tax_amount = subtotal * 0.18
        discount_amount = subtotal * random.choice([0, 0.05, 0.10])
        shipping_cost = random.choices([0, 99, 199, 299], weights=[30, 40, 20, 10])[0]
        total_amount = subtotal + tax_amount - discount_amount + shipping_cost

        expected_delivery = order_date + timedelta(days=random.randint(3, 10))
        actual_delivery = expected_delivery + timedelta(days=random.randint(-2, 3)) if order_status == 'Delivered' else None

        orders_data.append((
            order_id, order_number, customer_id, order_date, order_status, payment_method,
            payment_status, round(subtotal, 2), round(tax_amount, 2), round(discount_amount, 2),
            shipping_cost, round(total_amount, 2), expected_delivery, actual_delivery, None, order_date, order_date
        ))
        order_count += 1
        # Progress indicator
        if order_count % 500 == 0:
            print(f"Generated {order_count} orders...")
        # Generate extra orders during festival seasons
        if is_festival_season and random.random() < 0.3 and order_count < target_orders:
            for _ in range(random.randint(1, 2)):
                if order_count >= target_orders:
                    break
                order_count += 1

    # Insert all data
    cursor.executemany('INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', orders_data)
    cursor.executemany('INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?, ?)', order_items_data)

    conn.commit()

    print("\n" + "=" * 80)
    print("E-COMMERCE DATABASE CREATED SUCCESSFULLY!")
    print("=" * 80)

    # Get statistics
    stats_queries = [
        ("Categories", "SELECT COUNT(*) FROM categories"),
        ("Products", "SELECT COUNT(*) FROM products"),
        ("Customers", "SELECT COUNT(*) FROM customers"),
        ("Orders", "SELECT COUNT(*) FROM orders"),
        ("Order Items", "SELECT COUNT(*) FROM order_items")
    ]
    print("DATABASE STATISTICS:")
    for name, query in stats_queries:
        cursor.execute(query)
        count = cursor.fetchone()[0]
        print(f"   • {name}: {count:,}")

    # Business metrics
    cursor.execute("SELECT SUM(total_amount) FROM orders WHERE order_status = 'Delivered'")
    total_revenue = cursor.fetchone()[0] or 0
    cursor.execute("SELECT AVG(total_amount) FROM orders WHERE order_status = 'Delivered'")
    avg_order_value = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(DISTINCT customer_id) FROM orders WHERE order_status = 'Delivered'")
    active_customers = cursor.fetchone()[0] or 0
    cursor.execute("SELECT MIN(order_date), MAX(order_date) FROM orders")
    date_range = cursor.fetchone()

    print(f"\nBUSINESS METRICS:")
    print(f"   • Total Revenue: ₹{total_revenue:,.2f}")
    print(f"   • Average Order Value: ₹{avg_order_value:,.2f}")
    print(f"   • Active Customers: {active_customers:,}")
    print(f"   • Date Range: {date_range[0]} to {date_range[1]}")
    print(f"\nSAMPLE QUERIES TO TRY:")
    sample_queries = [
        "What's our total revenue?",
        "Show top 10 customers by spending",
        "Which products are best sellers?",
        "What's the average order value?",
        "Show orders by status",
        "Which categories are most popular?",
        "Show monthly revenue trends",
        "List VIP customers"
    ]
    for query in sample_queries:
        print(f"   • '{query}'")
    print("="*80)
    conn.close()

if __name__ == "__main__":
    create_optimized_database()