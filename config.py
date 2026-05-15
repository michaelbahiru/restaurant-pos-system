MYSQL_HOST = 'localhost'
MYSQL_USER = 'root'
MYSQL_PASSWORD = 'MYSQL_PASSWORD'
MYSQL_DB = 'restaurant_pos'


'''
CREATE DATABASE restaurant_pos;

Use restaurant_pos;

CREATE TABLE staff (
  staff_id int NOT NULL AUTO_INCREMENT,
  first_name varchar(50) DEFAULT NULL,
  last_name varchar(50) DEFAULT NULL,
  role varchar(20) DEFAULT NULL,
  password_hash varchar(255) DEFAULT NULL,
  PRIMARY KEY (`staff_id`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci'


SHOW CREATE TABLE menu_items;

'CREATE TABLE `menu_items` (
  `menu_item_id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) DEFAULT NULL,
  `description` text,
  `category` varchar(50) DEFAULT NULL,
  `base_price` decimal(10,2) DEFAULT NULL,
  `is_available` tinyint(1) DEFAULT NULL,
  PRIMARY KEY (`menu_item_id`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci'


SHOW CREATE TABLE orders;

'CREATE TABLE `orders` (
  `order_id` int NOT NULL AUTO_INCREMENT,
  `staff_id` int DEFAULT NULL,
  `table_number` int DEFAULT NULL,
  `order_status` varchar(50) DEFAULT NULL,
  `order_datetime` datetime DEFAULT NULL,
  `total_amount` decimal(10,2) DEFAULT NULL,
  `order_source` varchar(20) DEFAULT NULL,
  PRIMARY KEY (`order_id`),
  KEY `staff_id` (`staff_id`),
  CONSTRAINT `orders_ibfk_1` FOREIGN KEY (`staff_id`) REFERENCES `staff` (`staff_id`)
) ENGINE=InnoDB AUTO_INCREMENT=19 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci'

ALTER TABLE orders MODIFY staff_id INT NULL; We tried to generate the QR code the 
error happens it requier staff id while a random customer don't have.

ALTER TABLE orders ADD order_source VARCHAR(20); WE ADD THIS ATRIBUTE(COLUMN) FOR BI 
PURPOSE. TO TRACK WHICH ORDERS FROM WAITER AND FROM CUSTOMERS.



SHOW CREATE TABLE order_items;

'CREATE TABLE `order_items` (
  `order_item_id` int NOT NULL AUTO_INCREMENT,
  `order_id` int DEFAULT NULL,
  `menu_item_id` int DEFAULT NULL,
  `quantity` int DEFAULT NULL,
  `price_at_sale` decimal(10,2) DEFAULT NULL,
  `notes` text,
  PRIMARY KEY (`order_item_id`),
  KEY `order_id` (`order_id`),
  KEY `menu_item_id` (`menu_item_id`),
  CONSTRAINT `order_items_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `orders` (`order_id`),
  CONSTRAINT `order_items_ibfk_2` FOREIGN KEY (`menu_item_id`) REFERENCES `menu_items` (`menu_item_id`)
) ENGINE=InnoDB AUTO_INCREMENT=44 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci'


SHOW CREATE TABLE payments;

'CREATE TABLE `payments` (
  `payment_id` int NOT NULL AUTO_INCREMENT,
  `order_id` int DEFAULT NULL,
  `method` varchar(20) DEFAULT NULL,
  `amount` decimal(10,2) DEFAULT NULL,
  `payment_datetime` datetime DEFAULT NULL,
  PRIMARY KEY (`payment_id`),
  KEY `order_id` (`order_id`),
  CONSTRAINT `payments_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `orders` (`order_id`)
) ENGINE=InnoDB AUTO_INCREMENT=20 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci'


ALTER TABLE orders MODIFY staff_id INT NULL;
ALTER TABLE orders ADD order_source VARCHAR(20);

'''