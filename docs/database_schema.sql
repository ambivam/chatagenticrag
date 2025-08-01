
-- Database Schema for Agentic RAG BDD Test Generator
-- MySQL Database Schema

-- Create database (run this separately if needed)
-- CREATE DATABASE IF NOT EXISTS agentic_rag_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- USE agentic_rag_db;

-- Query logs table - tracks all Stage 1 queries
CREATE TABLE IF NOT EXISTS query_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    query_text TEXT NOT NULL,
    sources_used JSON,
    results_count INT DEFAULT 0,
    stage VARCHAR(50) NOT NULL,
    execution_time_ms INT DEFAULT NULL,
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_session_id (session_id),
    INDEX idx_stage (stage),
    INDEX idx_created_at (created_at),
    INDEX idx_success (success)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Test case logs table - tracks all generated BDD test cases
CREATE TABLE IF NOT EXISTS test_case_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    test_case_content TEXT NOT NULL,
    test_case_hash VARCHAR(64) NOT NULL,
    requirements JSON,
    sources_used JSON,
    intent VARCHAR(100) DEFAULT NULL,
    similarity_score DECIMAL(5,3) DEFAULT NULL,
    is_duplicate BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_session_id (session_id),
    INDEX idx_test_case_hash (test_case_hash),
    INDEX idx_created_at (created_at),
    INDEX idx_is_duplicate (is_duplicate)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Source performance table - tracks performance of different data sources
CREATE TABLE IF NOT EXISTS source_performance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source_name VARCHAR(50) NOT NULL,
    query_session_id VARCHAR(255) NOT NULL,
    response_time_ms INT NOT NULL,
    results_count INT DEFAULT 0,
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_source_name (source_name),
    INDEX idx_query_session_id (query_session_id),
    INDEX idx_created_at (created_at),
    INDEX idx_success (success)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- User sessions table - tracks user sessions and activity
CREATE TABLE IF NOT EXISTS user_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255) UNIQUE NOT NULL,
    session_type ENUM('stage1', 'stage2', 'combined') NOT NULL,
    user_identifier VARCHAR(255) DEFAULT NULL,
    stage1_session_id VARCHAR(255) DEFAULT NULL,
    total_queries INT DEFAULT 0,
    total_test_cases INT DEFAULT 0,
    sources_used JSON,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL,
    session_duration_minutes INT DEFAULT NULL,
    
    -- Indexes for performance
    INDEX idx_session_id (session_id),
    INDEX idx_session_type (session_type),
    INDEX idx_started_at (started_at),
    INDEX idx_last_activity (last_activity)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Document processing logs - tracks document processing for FAISS
CREATE TABLE IF NOT EXISTS document_processing_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    file_path VARCHAR(500) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size_bytes BIGINT DEFAULT NULL,
    chunks_created INT DEFAULT 0,
    processing_time_ms INT DEFAULT NULL,
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT DEFAULT NULL,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_file_name (file_name),
    INDEX idx_file_type (file_type),
    INDEX idx_processed_at (processed_at),
    INDEX idx_success (success)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- System metrics table - tracks system performance and usage
CREATE TABLE IF NOT EXISTS system_metrics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(15,4) NOT NULL,
    metric_unit VARCHAR(50) DEFAULT NULL,
    metric_category VARCHAR(50) DEFAULT NULL,
    additional_data JSON DEFAULT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_metric_name (metric_name),
    INDEX idx_metric_category (metric_category),
    INDEX idx_recorded_at (recorded_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Configuration table - stores application configuration
CREATE TABLE IF NOT EXISTS app_configuration (
    id INT AUTO_INCREMENT PRIMARY KEY,
    config_key VARCHAR(100) UNIQUE NOT NULL,
    config_value TEXT NOT NULL,
    config_type ENUM('string', 'integer', 'float', 'boolean', 'json') DEFAULT 'string',
    description TEXT DEFAULT NULL,
    is_sensitive BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_config_key (config_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Sample business data tables (examples for testing)

-- Customers table - sample business data
CREATE TABLE IF NOT EXISTS customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(50) UNIQUE NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20) DEFAULT NULL,
    address TEXT DEFAULT NULL,
    city VARCHAR(100) DEFAULT NULL,
    state VARCHAR(50) DEFAULT NULL,
    country VARCHAR(50) DEFAULT NULL,
    registration_date DATE DEFAULT NULL,
    status ENUM('active', 'inactive', 'suspended') DEFAULT 'active',
    customer_type ENUM('individual', 'business') DEFAULT 'individual',
    notes TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_customer_id (customer_id),
    INDEX idx_email (email),
    INDEX idx_status (status),
    INDEX idx_customer_type (customer_type),
    INDEX idx_registration_date (registration_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Orders table - sample business data
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(50) UNIQUE NOT NULL,
    customer_id VARCHAR(50) NOT NULL,
    order_date DATE NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    status ENUM('pending', 'processing', 'shipped', 'delivered', 'cancelled') DEFAULT 'pending',
    payment_method VARCHAR(50) DEFAULT NULL,
    shipping_address TEXT DEFAULT NULL,
    billing_address TEXT DEFAULT NULL,
    notes TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_order_id (order_id),
    INDEX idx_customer_id (customer_id),
    INDEX idx_order_date (order_date),
    INDEX idx_status (status),
    INDEX idx_total_amount (total_amount),
    
    -- Foreign key constraint
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Products table - sample business data
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id VARCHAR(50) UNIQUE NOT NULL,
    product_name VARCHAR(255) NOT NULL,
    description TEXT DEFAULT NULL,
    category VARCHAR(100) DEFAULT NULL,
    price DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    stock_quantity INT DEFAULT 0,
    status ENUM('active', 'inactive', 'discontinued') DEFAULT 'active',
    manufacturer VARCHAR(100) DEFAULT NULL,
    specifications JSON DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_product_id (product_id),
    INDEX idx_product_name (product_name),
    INDEX idx_category (category),
    INDEX idx_status (status),
    INDEX idx_price (price)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Support tickets table - sample business data
CREATE TABLE IF NOT EXISTS support_tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id VARCHAR(50) UNIQUE NOT NULL,
    customer_id VARCHAR(50) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    priority ENUM('low', 'medium', 'high', 'critical') DEFAULT 'medium',
    status ENUM('open', 'in_progress', 'resolved', 'closed') DEFAULT 'open',
    category VARCHAR(100) DEFAULT NULL,
    assigned_to VARCHAR(100) DEFAULT NULL,
    resolution TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL,
    
    -- Indexes for performance
    INDEX idx_ticket_id (ticket_id),
    INDEX idx_customer_id (customer_id),
    INDEX idx_priority (priority),
    INDEX idx_status (status),
    INDEX idx_category (category),
    INDEX idx_created_at (created_at),
    
    -- Foreign key constraint
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert sample configuration data
INSERT INTO app_configuration (config_key, config_value, config_type, description) VALUES
('max_results_per_source', '50', 'integer', 'Maximum number of results to retrieve from each data source'),
('chunk_size', '1000', 'integer', 'Default chunk size for document processing'),
('chunk_overlap', '200', 'integer', 'Default overlap between document chunks'),
('similarity_threshold', '0.3', 'float', 'Minimum similarity threshold for FAISS search'),
('session_timeout_hours', '24', 'integer', 'Session timeout in hours'),
('enable_query_logging', 'true', 'boolean', 'Enable logging of all queries'),
('enable_performance_tracking', 'true', 'boolean', 'Enable performance metrics tracking')
ON DUPLICATE KEY UPDATE 
    config_value = VALUES(config_value),
    updated_at = CURRENT_TIMESTAMP;

-- Insert sample customers
INSERT INTO customers (customer_id, first_name, last_name, email, phone, city, state, country, registration_date, status, customer_type) VALUES
('CUST001', 'John', 'Doe', 'john.doe@email.com', '+1-555-0101', 'New York', 'NY', 'USA', '2023-01-15', 'active', 'individual'),
('CUST002', 'Jane', 'Smith', 'jane.smith@email.com', '+1-555-0102', 'Los Angeles', 'CA', 'USA', '2023-02-20', 'active', 'individual'),
('CUST003', 'Acme Corp', 'Business', 'contact@acmecorp.com', '+1-555-0103', 'Chicago', 'IL', 'USA', '2023-03-10', 'active', 'business'),
('CUST004', 'Bob', 'Johnson', 'bob.johnson@email.com', '+1-555-0104', 'Houston', 'TX', 'USA', '2023-04-05', 'active', 'individual'),
('CUST005', 'Tech Solutions Inc', 'Business', 'info@techsolutions.com', '+1-555-0105', 'Seattle', 'WA', 'USA', '2023-05-12', 'active', 'business')
ON DUPLICATE KEY UPDATE updated_at = CURRENT_TIMESTAMP;

-- Insert sample products
INSERT INTO products (product_id, product_name, description, category, price, stock_quantity, status, manufacturer) VALUES
('PROD001', 'Wireless Headphones', 'High-quality wireless headphones with noise cancellation', 'Electronics', 199.99, 50, 'active', 'AudioTech'),
('PROD002', 'Smartphone Case', 'Protective case for smartphones with drop protection', 'Accessories', 29.99, 200, 'active', 'ProtectCorp'),
('PROD003', 'Laptop Stand', 'Adjustable laptop stand for ergonomic working', 'Office Supplies', 79.99, 75, 'active', 'ErgoDesk'),
('PROD004', 'USB Cable', 'High-speed USB-C cable for charging and data transfer', 'Accessories', 19.99, 300, 'active', 'CableTech'),
('PROD005', 'Wireless Mouse', 'Ergonomic wireless mouse with precision tracking', 'Electronics', 49.99, 120, 'active', 'MouseCorp')
ON DUPLICATE KEY UPDATE updated_at = CURRENT_TIMESTAMP;

-- Insert sample orders
INSERT INTO orders (order_id, customer_id, order_date, total_amount, status, payment_method, notes) VALUES
('ORD001', 'CUST001', '2024-01-15', 199.99, 'delivered', 'credit_card', 'Customer requested express shipping'),
('ORD002', 'CUST002', '2024-01-20', 109.98, 'delivered', 'paypal', 'Gift wrapping requested'),
('ORD003', 'CUST003', '2024-02-01', 599.95, 'processing', 'bank_transfer', 'Bulk order for office supplies'),
('ORD004', 'CUST001', '2024-02-10', 49.99, 'shipped', 'credit_card', 'Repeat customer'),
('ORD005', 'CUST004', '2024-02-15', 249.98, 'pending', 'credit_card', 'Customer requested delivery confirmation')
ON DUPLICATE KEY UPDATE updated_at = CURRENT_TIMESTAMP;

-- Insert sample support tickets
INSERT INTO support_tickets (ticket_id, customer_id, subject, description, priority, status, category, assigned_to) VALUES
('TKT001', 'CUST001', 'Login Issues', 'Customer unable to login to account after password reset', 'high', 'resolved', 'Authentication', 'support_agent_1'),
('TKT002', 'CUST002', 'Payment Processing Error', 'Payment failed during checkout process', 'critical', 'in_progress', 'Payment', 'support_agent_2'),
('TKT003', 'CUST003', 'Bulk Order Inquiry', 'Questions about bulk pricing and delivery options', 'medium', 'open', 'Sales', 'sales_agent_1'),
('TKT004', 'CUST004', 'Product Defect', 'Wireless headphones not charging properly', 'high', 'open', 'Product Quality', 'support_agent_1'),
('TKT005', 'CUST005', 'Account Setup', 'Need help setting up business account features', 'low', 'resolved', 'Account Management', 'support_agent_3')
ON DUPLICATE KEY UPDATE updated_at = CURRENT_TIMESTAMP;

-- Create views for common queries

-- View for active customer summary
CREATE OR REPLACE VIEW active_customers_summary AS
SELECT 
    customer_id,
    CONCAT(first_name, ' ', last_name) as full_name,
    email,
    customer_type,
    registration_date,
    (SELECT COUNT(*) FROM orders WHERE orders.customer_id = customers.customer_id) as total_orders,
    (SELECT COUNT(*) FROM support_tickets WHERE support_tickets.customer_id = customers.customer_id) as total_tickets
FROM customers 
WHERE status = 'active';

-- View for recent activity summary
CREATE OR REPLACE VIEW recent_activity_summary AS
SELECT 
    'query' as activity_type,
    session_id as activity_id,
    query_text as description,
    created_at as activity_date
FROM query_logs 
WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
UNION ALL
SELECT 
    'test_case' as activity_type,
    session_id as activity_id,
    CONCAT('Generated BDD test case: ', LEFT(test_case_content, 50), '...') as description,
    created_at as activity_date
FROM test_case_logs 
WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
ORDER BY activity_date DESC;

-- View for system performance metrics
CREATE OR REPLACE VIEW system_performance_summary AS
SELECT 
    source_name,
    COUNT(*) as total_queries,
    AVG(response_time_ms) as avg_response_time,
    MIN(response_time_ms) as min_response_time,
    MAX(response_time_ms) as max_response_time,
    SUM(CASE WHEN success = TRUE THEN 1 ELSE 0 END) as successful_queries,
    (SUM(CASE WHEN success = TRUE THEN 1 ELSE 0 END) / COUNT(*)) * 100 as success_rate
FROM source_performance 
WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
GROUP BY source_name;

-- Create stored procedures for common operations

DELIMITER //

-- Procedure to log a query session
CREATE PROCEDURE LogQuerySession(
    IN p_session_id VARCHAR(255),
    IN p_query_text TEXT,
    IN p_sources_used JSON,
    IN p_results_count INT,
    IN p_stage VARCHAR(50),
    IN p_execution_time_ms INT,
    IN p_success BOOLEAN,
    IN p_error_message TEXT
)
BEGIN
    INSERT INTO query_logs (
        session_id, query_text, sources_used, results_count, 
        stage, execution_time_ms, success, error_message
    ) VALUES (
        p_session_id, p_query_text, p_sources_used, p_results_count,
        p_stage, p_execution_time_ms, p_success, p_error_message
    );
END //

-- Procedure to log test case generation
CREATE PROCEDURE LogTestCaseGeneration(
    IN p_session_id VARCHAR(255),
    IN p_test_case_content TEXT,
    IN p_test_case_hash VARCHAR(64),
    IN p_requirements JSON,
    IN p_sources_used JSON,
    IN p_intent VARCHAR(100),
    IN p_similarity_score DECIMAL(5,3),
    IN p_is_duplicate BOOLEAN
)
BEGIN
    INSERT INTO test_case_logs (
        session_id, test_case_content, test_case_hash, requirements,
        sources_used, intent, similarity_score, is_duplicate
    ) VALUES (
        p_session_id, p_test_case_content, p_test_case_hash, p_requirements,
        p_sources_used, p_intent, p_similarity_score, p_is_duplicate
    );
END //

-- Procedure to clean up old data
CREATE PROCEDURE CleanupOldData(IN p_days_old INT)
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE cleanup_date TIMESTAMP;
    
    SET cleanup_date = DATE_SUB(NOW(), INTERVAL p_days_old DAY);
    
    -- Clean up old query logs
    DELETE FROM query_logs WHERE created_at < cleanup_date;
    
    -- Clean up old test case logs
    DELETE FROM test_case_logs WHERE created_at < cleanup_date;
    
    -- Clean up old source performance logs
    DELETE FROM source_performance WHERE created_at < cleanup_date;
    
    -- Clean up old document processing logs
    DELETE FROM document_processing_logs WHERE processed_at < cleanup_date;
    
    -- Clean up old system metrics
    DELETE FROM system_metrics WHERE recorded_at < cleanup_date;
    
    SELECT ROW_COUNT() as rows_deleted;
END //

DELIMITER ;

-- Create triggers for automatic updates

-- Trigger to update user session activity
DELIMITER //
CREATE TRIGGER update_session_activity 
AFTER INSERT ON query_logs
FOR EACH ROW
BEGIN
    INSERT INTO user_sessions (session_id, session_type, total_queries, last_activity)
    VALUES (NEW.session_id, NEW.stage, 1, NOW())
    ON DUPLICATE KEY UPDATE 
        total_queries = total_queries + 1,
        last_activity = NOW();
END //
DELIMITER ;

-- Trigger to update test case count in user sessions
DELIMITER //
CREATE TRIGGER update_test_case_count 
AFTER INSERT ON test_case_logs
FOR EACH ROW
BEGIN
    UPDATE user_sessions 
    SET total_test_cases = total_test_cases + 1,
        last_activity = NOW()
    WHERE session_id = NEW.session_id;
END //
DELIMITER ;

-- Grant permissions (adjust as needed for your environment)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON agentic_rag_db.* TO 'app_user'@'localhost';
-- FLUSH PRIVILEGES;

-- Show table status
SELECT 
    TABLE_NAME,
    TABLE_ROWS,
    DATA_LENGTH,
    INDEX_LENGTH,
    CREATE_TIME
FROM information_schema.TABLES 
WHERE TABLE_SCHEMA = DATABASE()
ORDER BY TABLE_NAME;
