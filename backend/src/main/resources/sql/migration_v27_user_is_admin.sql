-- 给 user 表增加 is_admin 字段，标识管理员身份
ALTER TABLE `user` ADD COLUMN is_admin TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否为管理员 0=否 1=是' AFTER user_type;