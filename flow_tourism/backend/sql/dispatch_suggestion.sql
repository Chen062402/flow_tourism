CREATE TABLE IF NOT EXISTS schedule_suggestion (
  id INT AUTO_INCREMENT PRIMARY KEY,
  forecast_id INT NOT NULL COMMENT '关联预测记录ID',
  suggestion_content TEXT NOT NULL COMMENT '调度建议内容',
  priority TINYINT DEFAULT 2 COMMENT '优先级：1高 2中 3低',
  status TINYINT DEFAULT 0 COMMENT '执行状态：0未执行 1已执行 2作废',
  create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  update_time DATETIME ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_forecast (forecast_id),
  CONSTRAINT fk_schedule_forecast FOREIGN KEY (forecast_id) REFERENCES forecast(id)
) COMMENT '智能调度建议表';
