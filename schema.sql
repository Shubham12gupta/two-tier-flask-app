CREATE DATABASE IF NOT EXISTS resume_ai;
USE resume_ai;

CREATE TABLE IF NOT EXISTS job_roles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  role VARCHAR(100) NOT NULL,
  required_skills TEXT,
  min_exp FLOAT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS candidates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(200),
  email VARCHAR(200),
  skills TEXT,
  experience_years FLOAT DEFAULT 0,
  resume_score FLOAT DEFAULT 0,
  resume_file VARCHAR(255),
  applied_role VARCHAR(200),
  status ENUM('Pending','Shortlisted','Rejected') DEFAULT 'Pending',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO job_roles (role, required_skills, min_exp) VALUES
('Python Developer','python,flask,django,sql,mysql,rest',1);
