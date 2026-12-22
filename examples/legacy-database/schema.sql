CREATE TABLE tbl_users (
  user_id INT,
  username VARCHAR(50),
  email VARCHAR(100),
  pass VARCHAR(255),
  created VARCHAR(30),
  KEY idx_user_id (user_id),
  KEY idx_user_id_2 (user_id),
  KEY idx_email (email),
  KEY idx_email_dup (email)
) ENGINE=MyISAM DEFAULT CHARSET=latin1;

CREATE TABLE Customers (
  cust_id INT NOT NULL,
  cust_name VARCHAR(100),
  customer_email VARCHAR(100),
  phone VARCHAR(20),
  address TEXT,
  user_id VARCHAR(50),
  PRIMARY KEY (cust_id),
  KEY idx_cust_name (cust_name),
  KEY idx_cust_name2 (cust_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

CREATE TABLE tbl_products (
  product_id INT,
  prod_name VARCHAR(255),
  price DECIMAL(10,2),
  stock INT,
  category_id INT,
  supplier_id INT,
  owner_id INT,
  KEY idx_product_id (product_id),
  KEY idx_category_id (category_id)
) ENGINE=MyISAM DEFAULT CHARSET=latin1;

CREATE TABLE Categories (
  cat_id INT NOT NULL,
  cat_name VARCHAR(100),
  parent_cat INT,
  PRIMARY KEY (cat_id)
) ENGINE=InnoDB;

CREATE TABLE tbl_orders (
  order_id INT,
  customer_id INT,
  cust_id INT,
  user_id INT,
  order_date VARCHAR(50),
  total VARCHAR(20),
  status VARCHAR(20),
  owner_id INT,
  KEY idx_customer_id (customer_id),
  KEY idx_customer_id_2 (customer_id),
  KEY idx_cust_id (cust_id),
  KEY idx_order_id (order_id)
) ENGINE=MyISAM DEFAULT CHARSET=latin1;

CREATE TABLE order_details (
  id INT,
  order_id INT,
  product_id INT,
  qty INT,
  price VARCHAR(20),
  owner_id INT
) ENGINE=MyISAM;

CREATE TABLE tbl_payments (
  payment_id INT NOT NULL,
  order_id INT,
  customer_id INT,
  amount DECIMAL(10,2),
  method VARCHAR(30),
  paid_at DATETIME,
  PRIMARY KEY (payment_id),
  KEY idx_order_id (order_id),
  KEY idx_order_id_dup (order_id)
) ENGINE=InnoDB;

CREATE TABLE reviews_tbl (
  review_id INT,
  product_id INT,
  user_id VARCHAR(100),
  customer_id INT,
  rating INT,
  comment TEXT,
  owner_id INT,
  KEY idx_product_id (product_id),
  KEY idx_user_id (user_id)
) ENGINE=MyISAM DEFAULT CHARSET=latin1;

CREATE TABLE tbl_suppliers (
  supplier_id INT NOT NULL,
  supplier_name VARCHAR(150),
  contact VARCHAR(100),
  owner_id INT,
  PRIMARY KEY (supplier_id)
) ENGINE=InnoDB;

CREATE TABLE audit_log (
  log_id INT,
  user_id INT,
  cust_id INT,
  customer_id INT,
  product_id INT,
  order_id INT,
  owner_id INT,
  action VARCHAR(100),
  created_at VARCHAR(50),
  KEY idx_user_id (user_id),
  KEY idx_owner_id (owner_id),
  KEY idx_owner_id_2 (owner_id)
) ENGINE=MyISAM;

CREATE TABLE settings (
  setting_key VARCHAR(100),
  setting_value TEXT,
  user_id VARCHAR(36),
  owner_id VARCHAR(36)
) ENGINE=MyISAM;
