-- ============================================
-- Campus Repair System Test Data
-- Time Range: 2025-09-01 to 2026-05-20
-- ============================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ============================================
-- 1. Users (基础用户数据)
-- ============================================
INSERT INTO `users` (`id`, `username`, `password_hash`, `email`, `phone`, `role`, `avatar`, `status`, `created_at`) VALUES
(1, 'admin', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'admin@campus.edu.cn', '13800000001', 'admin', NULL, 'active', '2025-09-01 08:00:00'),
(2, 'worker_zhang', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'zhang@campus.edu.cn', '13800000002', 'worker', NULL, 'active', '2025-09-01 08:30:00'),
(3, 'worker_li', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'li@campus.edu.cn', '13800000003', 'worker', NULL, 'active', '2025-09-01 09:00:00'),
(4, 'worker_wang', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'wang@campus.edu.cn', '13800000004', 'worker', NULL, 'active', '2025-09-01 09:30:00'),
(5, 'student_001', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'stu001@campus.edu.cn', '13900000001', 'student', NULL, 'active', '2025-09-05 10:00:00'),
(6, 'student_002', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'stu002@campus.edu.cn', '13900000002', 'student', NULL, 'active', '2025-09-05 10:30:00'),
(7, 'student_003', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'stu003@campus.edu.cn', '13900000003', 'student', NULL, 'active', '2025-09-06 11:00:00'),
(8, 'student_004', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'stu004@campus.edu.cn', '13900000004', 'student', NULL, 'active', '2025-09-08 14:00:00'),
(9, 'student_005', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILp92S.0i', 'stu005@campus.edu.cn', '13900000005', 'student', NULL, 'active', '2025-09-10 15:00:00');

-- ============================================
-- 2. Student Profiles
-- ============================================
INSERT INTO `student_profiles` (`user_id`, `student_number`, `college`, `major`, `dormitory_building`, `dormitory_room`) VALUES
(5, '2023001', '计算机学院', '软件工程', 'A栋', '301'),
(6, '2023002', '机械学院', '机械工程', 'B栋', '205'),
(7, '2023003', '电子学院', '电子信息', 'A栋', '402'),
(8, '2023004', '文学院', '汉语言文学', 'C栋', '108'),
(9, '2023005', '经管学院', '工商管理', 'B栋', '312');

-- ============================================
-- 3. Worker Profiles
-- ============================================
INSERT INTO `worker_profiles` (`user_id`, `worker_number`, `specialty`, `work_area`, `rating`, `total_completed`, `status`) VALUES
(2, 'W001', 'electric', 'A栋,B栋', 4.8, 156, 'active'),
(3, 'W002', 'water', 'C栋,D栋', 4.6, 142, 'active'),
(4, 'W003', 'general', '全校', 4.7, 138, 'active');

-- ============================================
-- 4. Repair Categories
-- ============================================
INSERT INTO `repair_categories` (`id`, `category_name`, `description`, `icon`, `keywords`, `priority_weight`, `is_active`) VALUES
(1, '电器维修', '空调、风扇、灯具等电器设备维修', 'lightbulb', '["空调", "风扇", "灯", "插座", "开关"]', 2, 1),
(2, '水管维修', '水龙头、管道、马桶等水路设施维修', 'droplet', '["水", "龙头", "管道", "漏水", "堵塞"]', 2, 1),
(3, '家具维修', '桌椅、床铺、柜子等家具维修', 'chair', '["桌", "椅", "床", "柜", "门"]', 1, 1),
(4, '网络维修', '网线、路由器、网络接口等网络设备维修', 'wifi', '["网", "网络", "wifi", "路由器"]', 3, 1),
(5, '门窗维修', '门锁、窗户、玻璃等门窗设施维修', 'door-open', '["门", "窗", "锁", "玻璃"]', 2, 1),
(6, '其他维修', '其他类型维修服务', 'tools', '["其他"]', 1, 1);

-- ============================================
-- 5. Equipment Assets
-- ============================================
INSERT INTO `equipment_assets` (`asset_code`, `qr_code`, `barcode`, `equipment_name`, `model`, `manufacturer`, `category`, `location`, `purchase_date`, `warranty_period`, `warranty_expiry`, `status`, `responsible_worker_id`, `total_repair_count`, `last_repair_date`) VALUES
('EQ-AC-001', '/uploads/qr_codes/qr_EQUIPMENT_EQ-AC-001.png', 'BAR001', '中央空调主机', 'KFR-72LW', '格力电器', '空调', 'A栋一楼大厅', '2023-06-15', 36, '2026-06-15', 'normal', 2, 3, '2026-03-10 14:30:00'),
('EQ-AC-002', '/uploads/qr_codes/qr_EQUIPMENT_EQ-AC-002.png', 'BAR002', '分体式空调', 'KFR-35GW', '美的电器', '空调', 'B栋302室', '2023-08-20', 36, '2026-08-20', 'normal', 2, 2, '2026-01-15 10:20:00'),
('EQ-EL-001', '/uploads/qr_codes/qr_EQUIPMENT_EQ-EL-001.png', 'BAR003', '电梯主机', 'TKJ-1000', '三菱电梯', '电梯', 'A栋主楼', '2022-03-10', 24, '2024-03-10', 'maintenance', 2, 8, '2026-04-22 16:45:00'),
('EQ-WP-001', '/uploads/qr_codes/qr_EQUIPMENT_EQ-WP-001.png', 'BAR004', '生活水泵', 'ISG50-160', '南方泵业', '水泵', '地下泵房', '2023-01-05', 24, '2025-01-05', 'normal', 3, 5, '2026-02-18 09:15:00'),
('EQ-GN-001', '/uploads/qr_codes/qr_EQUIPMENT_EQ-GN-001.png', 'BAR005', '柴油发电机', 'GF-200', '玉柴动力', '发电机', '配电房', '2022-11-20', 36, '2025-11-20', 'normal', 2, 1, '2025-12-05 11:30:00'),
('EQ-AT-007', '/uploads/qr_codes/qr_EQ-AT-007_20260511231945.png', 'BAR006', '自动售货机', 'VM-2000', '友宝科技', '其他', 'A栋一楼', '2024-05-10', 12, '2025-05-10', 'broken', 4, 4, '2026-05-08 13:20:00');

-- ============================================
-- 6. Spare Parts Inventory
-- ============================================
INSERT INTO `spare_parts_inventory` (`part_code`, `part_name`, `category`, `specification`, `unit`, `current_stock`, `min_stock`, `max_stock`, `unit_price`, `supplier`, `storage_location`) VALUES
('SP-E001', 'LED灯管', '电器', 'T8 18W', '根', 85, 20, 200, 15.50, '飞利浦照明', '仓库A区'),
('SP-E002', '空气开关', '电器', 'C32 2P', '个', 42, 10, 100, 28.00, '正泰电器', '仓库A区'),
('SP-E003', '插座面板', '电器', '五孔 10A', '个', 68, 15, 150, 12.80, '公牛电器', '仓库A区'),
('SP-W001', 'PPR水管', '水管', 'DN20 4米', '根', 56, 10, 100, 18.50, '联塑管业', '仓库B区'),
('SP-W002', '水龙头', '水管', '全铜冷热水', '个', 35, 8, 80, 45.00, '九牧卫浴', '仓库B区'),
('SP-W003', '角阀', '水管', '全铜三角阀', '个', 48, 10, 100, 22.00, '九牧卫浴', '仓库B区'),
('SP-F001', '门锁芯', '五金', '通用型', '个', 32, 10, 80, 35.00, '固特锁业', '仓库C区'),
('SP-F002', '合页', '五金', '不锈钢 4寸', '副', 55, 15, 120, 8.50, '顶固五金', '仓库C区'),
('SP-N001', '网线', '网络', '超五类 100米', '卷', 12, 3, 30, 180.00, '安普布线', '仓库D区'),
('SP-N002', '水晶头', '网络', 'RJ45', '盒', 28, 5, 50, 15.00, '安普布线', '仓库D区');

-- ============================================
-- 7. Area Zones
-- ============================================
INSERT INTO `area_zones` (`zone_name`, `buildings`, `responsible_worker_ids`) VALUES
('教学区', '["A栋", "B栋", "C栋"]', '[2, 3]'),
('生活区', '["D栋", "E栋", "F栋"]', '[3, 4]');

-- ============================================
-- 8. Announcements
-- ============================================
INSERT INTO `announcements` (`title`, `content`, `publisher_id`, `publish_time`, `expire_time`, `is_active`) VALUES
('关于春季设备检修的通知', '各位师生：为保障校园设备正常运行，将于2026年3月进行全校设备春季检修工作。检修期间部分设备可能暂停使用，敬请谅解。', 1, '2026-03-01 09:00:00', '2026-03-31 23:59:59', 1),
('报修系统升级公告', '为提高服务质量，报修系统将于本周末进行升级维护，预计停机时间为周六凌晨2:00-6:00。', 1, '2026-04-15 14:30:00', NULL, 1);

-- ============================================
-- 9. Repair Requests (核心业务数据 - 时间均匀分布)
-- ============================================

-- September 2025 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20250905-001', 5, 1, '宿舍空调不制冷', '空调开机后只吹风不制冷，温度设定无效', 'A栋301室', 'high', 'completed', 2, '2025-09-05 14:30:00', '2025-09-06 16:20:00'),
('REQ-20250912-002', 6, 2, '卫生间水龙头漏水', '洗手池水龙头关不严，一直滴水', 'B栋205室卫生间', 'medium', 'completed', 3, '2025-09-12 09:15:00', '2025-09-12 15:40:00'),
('REQ-20250918-003', 7, 3, '书桌抽屉损坏', '书桌右侧抽屉滑轨断裂，无法推拉', 'A栋402室', 'low', 'completed', 4, '2025-09-18 16:45:00', '2025-09-20 10:30:00'),
('REQ-20250923-004', 8, 4, '宿舍网络不稳定', '网线接口接触不良，经常断网', 'C栋108室', 'high', 'completed', 2, '2025-09-23 11:20:00', '2025-09-23 17:50:00'),
('REQ-20250928-005', 9, 5, '阳台门锁故障', '阳台门锁芯卡住，无法正常开锁', 'B栋312室阳台', 'medium', 'completed', 4, '2025-09-28 13:00:00', '2025-09-29 11:15:00');

-- October 2025 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20251005-006', 5, 1, '教室投影仪故障', '301教室投影仪无法开机，指示灯不亮', 'A栋301教室', 'high', 'completed', 2, '2025-10-05 08:30:00', '2025-10-05 14:20:00'),
('REQ-20251011-007', 6, 2, '淋浴间花洒堵塞', '花洒水流很小，疑似水垢堵塞', 'B栋205室淋浴间', 'medium', 'completed', 3, '2025-10-11 19:30:00', '2025-10-12 10:45:00'),
('REQ-20251017-008', 7, 1, '台灯开关失灵', '台灯开关按下无反应，灯泡完好', 'A栋402室书桌', 'low', 'completed', 2, '2025-10-17 20:15:00', '2025-10-18 09:30:00'),
('REQ-20251023-009', 8, 3, '衣柜门合页松动', '衣柜左侧门合页螺丝松动，门板下垂', 'C栋108室', 'low', 'completed', 4, '2025-10-23 15:40:00', '2025-10-24 16:20:00'),
('REQ-20251029-010', 9, 4, 'WiFi信号弱', '宿舍角落WiFi信号很弱，经常掉线', 'B栋312室', 'medium', 'completed', 2, '2025-10-29 10:00:00', '2025-10-29 16:30:00');

-- November 2025 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20251104-011', 5, 2, '马桶水箱漏水', '马桶水箱持续进水，水位过高溢出', 'A栋301室卫生间', 'high', 'completed', 3, '2025-11-04 07:20:00', '2025-11-04 11:50:00'),
('REQ-20251110-012', 6, 5, '窗户玻璃破裂', '卧室窗户玻璃被风吹裂，有安全隐患', 'B栋205室卧室', 'high', 'completed', 4, '2025-11-10 14:00:00', '2025-11-11 15:30:00'),
('REQ-20251116-013', 7, 1, '电风扇噪音大', '电风扇运转时发出异常噪音', 'A栋402室', 'low', 'completed', 2, '2025-11-16 18:30:00', '2025-11-17 10:00:00'),
('REQ-20251122-014', 8, 3, '椅子腿断裂', '餐椅一条腿从连接处断裂', 'C栋108室餐厅', 'medium', 'completed', 4, '2025-11-22 12:15:00', '2025-11-23 14:40:00'),
('REQ-20251128-015', 9, 2, '厨房下水道堵塞', '洗菜盆下水缓慢，有异味', 'B栋312室厨房', 'medium', 'completed', 3, '2025-11-28 16:50:00', '2025-11-29 09:20:00');

-- December 2025 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20251203-016', 5, 1, '暖气不热', '暖气片温度很低，房间寒冷', 'A栋301室', 'high', 'completed', 2, '2025-12-03 08:00:00', '2025-12-03 15:30:00'),
('REQ-20251209-017', 6, 4, '网络端口无信号', '墙面网络接口插上网线无反应', 'B栋205室书房', 'medium', 'completed', 2, '2025-12-09 13:20:00', '2025-12-09 17:45:00'),
('REQ-20251215-018', 7, 5, '门锁钥匙转动困难', '卧室门锁需要用很大力气才能转动', 'A栋402室卧室', 'medium', 'completed', 4, '2025-12-15 19:00:00', '2025-12-16 10:30:00'),
('REQ-20251220-019', 8, 2, '热水器不出热水', '电热水器加热后仍无热水流出', 'C栋108室卫生间', 'high', 'completed', 3, '2025-12-20 07:30:00', '2025-12-20 13:15:00'),
('REQ-20251227-020', 9, 3, '床板断裂', '单人床中间床板出现裂纹并断裂', 'B栋312室卧室', 'medium', 'completed', 4, '2025-12-27 15:45:00', '2025-12-28 16:00:00');

-- January 2026 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20260105-021', 5, 1, '插座冒火花', '墙上的电源插座使用时冒火花，有焦味', 'A栋301室书桌旁', 'high', 'completed', 2, '2026-01-05 10:30:00', '2026-01-05 14:00:00'),
('REQ-20260111-022', 6, 2, '洗手盆下水管漏水', '洗手盆下方排水管接口处渗水', 'B栋205室卫生间', 'medium', 'completed', 3, '2026-01-11 11:00:00', '2026-01-11 16:30:00'),
('REQ-20260117-023', 7, 4, '路由器频繁重启', '宿舍路由器每隔几小时自动重启', 'A栋402室', 'medium', 'completed', 2, '2026-01-17 14:20:00', '2026-01-17 18:50:00'),
('REQ-20260123-024', 8, 5, '窗户把手脱落', '卧室窗户把手螺丝松动脱落', 'C栋108室卧室', 'low', 'completed', 4, '2026-01-23 09:40:00', '2026-01-23 15:20:00'),
('REQ-20260129-025', 9, 3, '书架层板下沉', '书架中间层板因承重过大而下沉变形', 'B栋312室书房', 'low', 'completed', 4, '2026-01-29 16:15:00', '2026-01-30 11:40:00');

-- February 2026 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20260204-026', 5, 2, '浴室地漏反味', '浴室地漏经常返出异味', 'A栋301室浴室', 'medium', 'completed', 3, '2026-02-04 18:30:00', '2026-02-05 10:00:00'),
('REQ-20260210-027', 6, 1, '日光灯闪烁', '天花板日光灯不停闪烁，影响学习', 'B栋205室', 'medium', 'completed', 2, '2026-02-10 19:00:00', '2026-02-11 09:30:00'),
('REQ-20260216-028', 7, 3, '抽屉拉手脱落', '书桌抽屉金属拉手螺丝孔滑丝脱落', 'A栋402室', 'low', 'completed', 4, '2026-02-16 13:45:00', '2026-02-17 14:20:00'),
('REQ-20260222-029', 8, 4, '网线水晶头损坏', '网线水晶头卡扣断裂，接触不良', 'C栋108室', 'medium', 'completed', 2, '2026-02-22 10:20:00', '2026-02-22 15:40:00'),
('REQ-20260228-030', 9, 5, '阳台推拉门卡顿', '阳台玻璃推拉门滑动困难，有异响', 'B栋312室阳台', 'low', 'completed', 4, '2026-02-28 15:00:00', '2026-03-01 10:30:00');

-- March 2026 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20260305-031', 5, 1, '空调遥控器失灵', '空调遥控器按键无反应，更换电池无效', 'A栋301室', 'medium', 'completed', 2, '2026-03-05 14:30:00', '2026-03-06 09:50:00'),
('REQ-20260311-032', 6, 2, '厨房水龙头生锈', '厨房水龙头表面严重生锈，出水发黄', 'B栋205室厨房', 'low', 'completed', 3, '2026-03-11 11:15:00', '2026-03-11 16:40:00'),
('REQ-20260317-033', 7, 3, '椅子靠背松动', '办公椅靠背与底座连接处松动摇晃', 'A栋402室', 'medium', 'completed', 4, '2026-03-17 16:00:00', '2026-03-18 11:30:00'),
('REQ-20260323-034', 8, 4, 'WiFi密码忘记', '需要重置宿舍WiFi路由器密码', 'C栋108室', 'low', 'completed', 2, '2026-03-23 13:20:00', '2026-03-23 17:00:00'),
('REQ-20260329-035', 9, 5, '房门密封条老化', '卧室房门底部密封条老化脱落', 'B栋312室卧室', 'low', 'completed', 4, '2026-03-29 10:45:00', '2026-03-30 14:15:00');

-- April 2026 (5 requests)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20260404-036', 5, 2, '马桶冲水无力', '马桶冲水按钮按下后水流很小', 'A栋301室卫生间', 'medium', 'completed', 3, '2026-04-04 08:30:00', '2026-04-04 13:50:00'),
('REQ-20260410-037', 6, 1, '电热水壶不通电', '电热水壶插电后指示灯不亮，无法加热', 'B栋205室', 'medium', 'completed', 2, '2026-04-10 19:20:00', '2026-04-11 10:00:00'),
('REQ-20260416-038', 7, 3, '衣柜门板变形', '衣柜右侧门板受潮变形，无法完全关闭', 'A栋402室', 'medium', 'completed', 4, '2026-04-16 14:00:00', '2026-04-17 15:30:00'),
('REQ-20260422-039', 8, 4, '网络速度慢', '宿舍网速很慢，下载速度不足1MB/s', 'C栋108室', 'high', 'completed', 2, '2026-04-22 10:30:00', '2026-04-22 16:20:00'),
('REQ-20260428-040', 9, 5, '窗户纱网破损', '卧室窗户纱网有一个大洞，蚊虫进入', 'B栋312室卧室', 'low', 'completed', 4, '2026-04-28 15:40:00', '2026-04-29 11:00:00');

-- May 2026 (5 requests, last one on 2026-05-20)
INSERT INTO `repair_requests` (`request_number`, `student_id`, `category_id`, `title`, `description`, `location`, `urgency_level`, `status`, `assigned_worker_id`, `created_at`, `completed_at`) VALUES
('REQ-20260503-041', 5, 1, '吊扇转速慢', '天花板吊扇最高档位转速也很慢', 'A栋301室', 'medium', 'completed', 2, '2026-05-03 13:00:00', '2026-05-04 09:40:00'),
('REQ-20260508-042', 6, 2, '淋浴喷头堵塞', '淋浴喷头出水不均匀，部分孔堵塞', 'B栋205室淋浴间', 'low', 'completed', 3, '2026-05-08 18:30:00', '2026-05-09 10:20:00'),
('REQ-20260513-043', 7, 3, '床头柜抽屉卡住', '床头柜抽屉推拉困难，经常卡住', 'A栋402室', 'low', 'completed', 4, '2026-05-13 16:15:00', '2026-05-14 14:30:00'),
('REQ-20260517-044', 8, 4, '网线接口松动', '墙面网线接口模块松动，网线容易脱落', 'C栋108室', 'medium', 'completed', 2, '2026-05-17 11:00:00', '2026-05-17 16:45:00'),
('REQ-20260520-045', 9, 5, '门锁钥匙孔堵塞', '卧室门锁钥匙孔内有异物，钥匙插入困难', 'B栋312室卧室', 'medium', 'pending', NULL, '2026-05-20 09:30:00', NULL);

SET FOREIGN_KEY_CHECKS = 1;
