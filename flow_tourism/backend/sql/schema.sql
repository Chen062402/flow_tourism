CREATE TABLE `admin_users` (
  `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  `username` VARCHAR(50) UNIQUE NOT NULL,
  `password_hash` VARCHAR(255) NOT NULL,
  `role` VARCHAR(50) DEFAULT 'manager'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `entrance` (
  `entrance_id` INT NOT NULL AUTO_INCREMENT COMMENT '入口ID',
  `entrance_name` VARCHAR(50) NOT NULL COMMENT '入口名称（南门、北门等）',
  `status` VARCHAR(20) DEFAULT '启用' COMMENT '状态：启用/停用',
  `device_info` VARCHAR(100) DEFAULT NULL COMMENT '闸机设备信息',
  `qr_code_url` TEXT DEFAULT NULL COMMENT '二维码图片访问地址',
  `qr_code_content` TEXT DEFAULT NULL COMMENT '二维码原始内容',
  `qr_code_generated_at` DATETIME DEFAULT NULL COMMENT '二维码生成时间',
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`entrance_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='入口表';

CREATE TABLE `entry_record` (
  `record_id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '记录ID',
  `ticket_number` VARCHAR(50) DEFAULT NULL COMMENT '门票号（支持模糊查询）',
  `visitor_device_id` VARCHAR(100) DEFAULT NULL COMMENT '游客设备标识（手机号/IC卡/MAC等，支持模糊查询）',
  `entry_time` DATETIME NOT NULL COMMENT '入园时间',
  `entrance_id` INT NOT NULL COMMENT '入口ID',
  `record_source` VARCHAR(20) DEFAULT NULL COMMENT '记录来源：设备/人工',
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`record_id`),
  KEY `idx_ticket_number` (`ticket_number`),
  KEY `idx_visitor_device_id` (`visitor_device_id`),
  KEY `idx_entry_time` (`entry_time`),
  KEY `idx_entrance_id` (`entrance_id`),
  CONSTRAINT `fk_entry_record_entrance` FOREIGN KEY (`entrance_id`) REFERENCES `entrance` (`entrance_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='入园记录明细表（支持模糊查询：设备/入口/时间）';

CREATE TABLE `hourly_aggregation` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `hour_start` DATETIME NOT NULL COMMENT '小时起始时间（如2026-04-11 10:00:00）',
  `entrance_id` INT NOT NULL COMMENT '入口ID',
  `people_count` INT NOT NULL DEFAULT 0 COMMENT '该小时该入口通过人数',
  `update_time` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_hour_entrance` (`hour_start`, `entrance_id`),
  KEY `idx_hour_start` (`hour_start`),
  KEY `idx_entrance_id` (`entrance_id`),
  CONSTRAINT `fk_hourly_entrance` FOREIGN KEY (`entrance_id`) REFERENCES `entrance` (`entrance_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='小时客流聚合表（用于仪表盘、趋势图）';

CREATE TABLE `holiday_config` (
  `holiday_id` INT NOT NULL AUTO_INCREMENT COMMENT '节假日唯一ID',
  `holiday_date` DATE NOT NULL COMMENT '节假日日期',
  `holiday_name` VARCHAR(50) NOT NULL COMMENT '节假日名称（如春节、劳动节）',
  `holiday_type` VARCHAR(20) DEFAULT '法定节假日' COMMENT '类型：法定节假日/调休日/周末/特殊活动日',
  `is_off_day` BOOLEAN DEFAULT TRUE COMMENT '是否放假（影响客流特征）',
  `year` INT GENERATED ALWAYS AS (YEAR(holiday_date)) STORED COMMENT '年份（生成列）',
  `description` TEXT DEFAULT NULL COMMENT '备注',
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`holiday_id`),
  UNIQUE KEY `uk_holiday_date` (`holiday_date`),
  KEY `idx_year` (`year`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='节假日配置表（管理员维护）';

CREATE TABLE `daily_traffic` (
  `date_id` DATE NOT NULL COMMENT '日期（主键）',
  `total_visitors` INT NOT NULL COMMENT '当日总入园人次（所有入口合计）',
  `weather` VARCHAR(20) DEFAULT NULL COMMENT '天气状况（晴/多云/雨等）',
  `high_temp` DECIMAL(5,2) DEFAULT NULL COMMENT '最高气温（℃）',
  `low_temp` DECIMAL(5,2) DEFAULT NULL COMMENT '最低气温（℃）',
  `is_holiday` BOOLEAN DEFAULT FALSE COMMENT '是否为节假日（由holiday_config自动标记）',
  `day_of_week` INT NOT NULL COMMENT '星期几（0=周一～6=周日）',
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`date_id`),
  KEY `idx_is_holiday` (`is_holiday`),
  KEY `idx_weather` (`weather`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='每日客流特征表（Spark MLlib训练用）';

CREATE TABLE `external_weather` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',
  `forecast_date` DATE NOT NULL COMMENT '预报日期',
  `weather_main` VARCHAR(20) DEFAULT NULL COMMENT '天气主类',
  `weather_desc` VARCHAR(50) DEFAULT NULL COMMENT '天气描述',
  `temp_high` DECIMAL(5,2) DEFAULT NULL COMMENT '最高气温（℃）',
  `temp_low` DECIMAL(5,2) DEFAULT NULL COMMENT '最低气温（℃）',
  `source` VARCHAR(30) DEFAULT 'openweathermap' COMMENT '数据来源',
  `fetched_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '抓取时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_forecast_date` (`forecast_date`),
  KEY `idx_forecast_date` (`forecast_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='外部天气预报表';

CREATE TABLE `forecast` (
  `forecast_id` INT NOT NULL AUTO_INCREMENT COMMENT '预测ID',
  `target_date` DATE NOT NULL COMMENT '预测目标日期',
  `predicted_visitors` INT NOT NULL COMMENT '预测客流量（人次）',
  `forecast_granularity` VARCHAR(10) DEFAULT 'day' COMMENT '粒度：day/hour',
  `model_version` VARCHAR(30) DEFAULT NULL COMMENT '模型版本号',
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '预测生成时间',
  PRIMARY KEY (`forecast_id`),
  UNIQUE KEY `uk_target_date` (`target_date`),
  KEY `idx_target_date` (`target_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预测结果表';

CREATE TABLE `schedule_suggestion` (
  `suggestion_id` INT NOT NULL AUTO_INCREMENT COMMENT '建议ID',
  `target_date` DATE NOT NULL COMMENT '建议适用日期',
  `suggestion_text` TEXT NOT NULL COMMENT '调度建议内容',
  `suggestion_level` VARCHAR(10) NOT NULL DEFAULT '中' COMMENT '建议级别：高/中/低',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0未执行 1已执行 2已作废',
  `execute_time` DATETIME DEFAULT NULL COMMENT '执行时间',
  `related_forecast_id` INT DEFAULT NULL COMMENT '关联的预测ID',
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '生成时间',
  `update_time` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`suggestion_id`),
  KEY `idx_target_date` (`target_date`),
  KEY `idx_related_forecast` (`related_forecast_id`),
  CONSTRAINT `fk_suggestion_forecast` FOREIGN KEY (`related_forecast_id`) REFERENCES `forecast` (`forecast_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='调度建议表';

CREATE TABLE IF NOT EXISTS qrcode (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `entrance_id` INT NOT NULL,
  `entrance_code` VARCHAR(64) NOT NULL,
  `payload` VARCHAR(128) UNIQUE NOT NULL,
  `expire_time` DATETIME NOT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX `idx_qrcode_entrance` (`entrance_id`),
  CONSTRAINT `fk_qrcode_entrance` FOREIGN KEY (`entrance_id`) REFERENCES `entrance` (`entrance_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
