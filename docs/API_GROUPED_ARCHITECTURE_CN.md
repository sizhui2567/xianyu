# API 分组架构文档（登录/订单/商品/通知/管理）

- 生成时间: 2026-03-28 01:08:18
- 来源: `docs/API_INTERFACE_ANALYSIS.md`
- 接口总数: 194

## 分组说明

- 登录: 登录、注册、验证码、会话认证与账号登录流程相关接口。
- 订单: 订单查询、刷新、发货、发货规则相关接口。
- 商品: 商品列表、详情、关键词回复、搜索、发布/擦亮、图片上传相关接口。
- 通知: 消息通知通道、模板、发送测试与消息推送相关接口。
- 管理: 后台管理、系统配置、日志、备份、更新、调度与健康检查接口。

## 总体时序图

```mermaid
sequenceDiagram
    participant U as 用户/管理员
    participant FE as 前端/调用方
    participant API as reply_server/bridge_api
    participant SVC as 业务服务层
    participant DB as db_manager(SQLite)
    participant BOT as XianyuAutoAsync
    participant EXT as 闲鱼/通知外部系统

    U->>FE: 发起操作
    FE->>API: 调用分组接口
    API->>SVC: 路由转业务逻辑
    SVC->>DB: 读写配置/订单/商品/日志
    SVC->>BOT: 调度账号自动化能力
    BOT->>EXT: 与闲鱼或通知端交互
    EXT-->>BOT: 返回结果
    BOT-->>SVC: 处理状态
    SVC-->>API: 组装响应
    API-->>FE: 返回结果
    FE-->>U: 展示状态
```

## 登录流程时序图

```mermaid
sequenceDiagram
    participant User as 用户
    participant API as /login /captcha/*
    participant DB as db_manager
    participant SEC as 登录风控/验证码

    User->>API: POST /login (username,password)
    API->>SEC: 检查IP/账号失败次数
    alt 需要验证码
        API-->>User: 返回 captcha_required=true
        User->>API: GET /captcha/generate
        API-->>User: captcha_id + 图片
        User->>API: POST /login + captcha_code
    end
    API->>DB: 校验用户密码
    DB-->>API: 校验结果
    API-->>User: token / 登录失败原因
```

## 订单流程时序图

```mermaid
sequenceDiagram
    participant Admin as 管理员
    participant API as /api/orders/*
    participant OrderSvc as order_status_handler
    participant DB as db_manager
    participant XY as 闲鱼侧

    Admin->>API: POST /api/orders/{id}/refresh
    API->>OrderSvc: 触发订单状态刷新
    OrderSvc->>XY: 查询最新订单状态
    XY-->>OrderSvc: 返回订单信息
    OrderSvc->>DB: 更新订单记录
    DB-->>OrderSvc: 写入成功
    OrderSvc-->>API: 刷新结果
    API-->>Admin: 最新状态
```

## 商品流程时序图

```mermaid
sequenceDiagram
    participant User as 运营用户
    participant API as /items/* /publish/*
    participant ProdSvc as 商品服务
    participant DB as db_manager
    participant BOT as XianyuAutoAsync
    participant XY as 闲鱼侧

    User->>API: 发起商品查询/更新/发布
    API->>ProdSvc: 参数校验与任务编排
    ProdSvc->>BOT: 执行自动化动作
    BOT->>XY: 获取或提交商品数据
    XY-->>BOT: 返回执行结果
    ProdSvc->>DB: 持久化商品/历史
    DB-->>ProdSvc: 保存成功
    ProdSvc-->>API: 结果对象
    API-->>User: 返回执行状态
```

## 通知流程时序图

```mermaid
sequenceDiagram
    participant Event as 业务事件
    participant API as /notification-* /send-*
    participant NotifySvc as 通知服务
    participant DB as db_manager
    participant Channel as 邮件/HTTP/Webhook

    Event->>API: 触发消息通知
    API->>NotifySvc: 读取模板与通道配置
    NotifySvc->>DB: 查询 channel/template
    DB-->>NotifySvc: 返回配置
    NotifySvc->>Channel: 发送通知
    Channel-->>NotifySvc: 发送结果
    NotifySvc->>DB: 记录通知日志
    NotifySvc-->>API: 发送结果
```

## 管理流程时序图

```mermaid
sequenceDiagram
    participant Admin as 管理员
    participant API as /admin/* /system/* /api/update/*
    participant MgmtSvc as 管理服务
    participant DB as db_manager
    participant Updater as auto_updater

    Admin->>API: 查询日志/用户/配置/更新状态
    API->>MgmtSvc: 管理操作分发
    alt 配置/数据操作
        MgmtSvc->>DB: 读写系统数据
        DB-->>MgmtSvc: 操作结果
    else 更新操作
        MgmtSvc->>Updater: 检查或应用更新
        Updater-->>MgmtSvc: 更新进度/结果
    end
    MgmtSvc-->>API: 管理结果
    API-->>Admin: 响应
```

## 登录接口

- 接口数量: 23

| Method | Path | Handler | Source | Line |
|---|---|---|---|---:|
| `GET` | `/admin/security/login-stats` | `get_login_security_stats` | `reply_server.py` | 1556 |
| `GET` | `/api/login-captcha-enabled` | `get_login_captcha_enabled` | `reply_server.py` | 4575 |
| `GET` | `/captcha/check-required` | `check_captcha_required` | `reply_server.py` | 935 |
| `GET` | `/captcha/generate` | `generate_captcha` | `reply_server.py` | 897 |
| `POST` | `/login` | `login` | `reply_server.py` | 1065 |
| `GET` | `/login-captcha-settings` | `get_login_captcha_settings` | `reply_server.py` | 4527 |
| `PUT` | `/login-captcha-settings` | `update_login_captcha_settings` | `reply_server.py` | 4547 |
| `PUT` | `/login-info-settings` | `update_login_info_settings` | `reply_server.py` | 4500 |
| `GET` | `/login-info-status` | `get_login_info_status` | `reply_server.py` | 4445 |
| `GET` | `/login.html` | `login_page` | `reply_server.py` | 956 |
| `POST` | `/logout` | `logout` | `reply_server.py` | 1311 |
| `POST` | `/password-login` | `password_login` | `reply_server.py` | 2874 |
| `GET` | `/password-login/check/{session_id}` | `check_password_login_status` | `reply_server.py` | 2974 |
| `GET` | `/qr-login/check/{session_id}` | `check_qr_code_status` | `reply_server.py` | 3221 |
| `GET` | `/qr-login/cooldown-status/{cookie_id}` | `get_qr_cookie_refresh_cooldown_status` | `reply_server.py` | 3655 |
| `POST` | `/qr-login/generate` | `generate_qr_code` | `reply_server.py` | 3201 |
| `POST` | `/qr-login/refresh-cookies` | `refresh_cookies_from_qr_login` | `reply_server.py` | 3521 |
| `POST` | `/qr-login/reset-cooldown/{cookie_id}` | `reset_qr_cookie_refresh_cooldown` | `reply_server.py` | 3613 |
| `POST` | `/register` | `register` | `reply_server.py` | 1838 |
| `GET` | `/register.html` | `register_page` | `reply_server.py` | 967 |
| `POST` | `/send-verification-code` | `send_verification_code` | `reply_server.py` | 1770 |
| `GET` | `/verify` | `verify` | `reply_server.py` | 1298 |
| `POST` | `/verify-captcha` | `verify_captcha` | `reply_server.py` | 1745 |

## 订单接口

- 接口数量: 12

| Method | Path | Handler | Source | Line |
|---|---|---|---|---:|
| `GET` | `/api/orders` | `get_user_orders` | `reply_server.py` | 7975 |
| `GET` | `/api/orders/stream` | `stream_user_orders` | `reply_server.py` | 8007 |
| `DELETE` | `/api/orders/{order_id}` | `delete_user_order` | `reply_server.py` | 8036 |
| `POST` | `/api/orders/{order_id}/deliver` | `manual_deliver_order` | `reply_server.py` | 8065 |
| `POST` | `/api/orders/{order_id}/refresh` | `refresh_order_status` | `reply_server.py` | 8437 |
| `GET` | `/delivery-logs/recent` | `get_recent_delivery_logs` | `reply_server.py` | 5947 |
| `GET` | `/delivery-rules` | `get_delivery_rules` | `reply_server.py` | 5923 |
| `POST` | `/delivery-rules` | `create_delivery_rule` | `reply_server.py` | 6023 |
| `GET` | `/delivery-rules/stats` | `get_delivery_stats` | `reply_server.py` | 5935 |
| `DELETE` | `/delivery-rules/{rule_id}` | `delete_delivery_rule` | `reply_server.py` | 6115 |
| `GET` | `/delivery-rules/{rule_id}` | `get_delivery_rule` | `reply_server.py` | 6051 |
| `PUT` | `/delivery-rules/{rule_id}` | `update_delivery_rule` | `reply_server.py` | 6066 |

## 商品接口

- 接口数量: 22

| Method | Path | Handler | Source | Line |
|---|---|---|---|---:|
| `GET` | `/api/sales` | `get_sales_data` | `reply_server.py` | 1319 |
| `GET` | `/api/sales/summary` | `get_sales_summary` | `reply_server.py` | 1439 |
| `DELETE` | `/item-reply/batch` | `batch_delete_item_reply` | `reply_server.py` | 7502 |
| `DELETE` | `/item-reply/{cookie_id}/{item_id}` | `delete_item_reply` | `reply_server.py` | 7473 |
| `GET` | `/item-reply/{cookie_id}/{item_id}` | `get_item_reply` | `reply_server.py` | 7525 |
| `PUT` | `/item-reply/{cookie_id}/{item_id}` | `update_item_reply` | `reply_server.py` | 7441 |
| `GET` | `/itemReplays` | `get_all_items` | `reply_server.py` | 7404 |
| `GET` | `/itemReplays/cookie/{cookie_id}` | `get_items_by_cookie` | `reply_server.py` | 7422 |
| `GET` | `/items` | `get_all_items` | `reply_server.py` | 6216 |
| `DELETE` | `/items/batch` | `batch_delete_items` | `reply_server.py` | 6521 |
| `GET` | `/items/cookie/{cookie_id}` | `get_items_by_cookie` | `reply_server.py` | 6395 |
| `POST` | `/items/get-all-from-account` | `get_all_items_from_account` | `reply_server.py` | 6848 |
| `POST` | `/items/get-by-page` | `get_items_by_page` | `reply_server.py` | 6895 |
| `POST` | `/items/search` | `search_items` | `reply_server.py` | 6246 |
| `POST` | `/items/search_multiple` | `search_multiple_pages` | `reply_server.py` | 6345 |
| `GET` | `/items/{cid}` | `get_items_list` | `reply_server.py` | 5201 |
| `DELETE` | `/items/{cookie_id}/{item_id}` | `delete_item_info` | `reply_server.py` | 6469 |
| `GET` | `/items/{cookie_id}/{item_id}` | `get_item_detail` | `reply_server.py` | 6415 |
| `PUT` | `/items/{cookie_id}/{item_id}` | `update_item_detail` | `reply_server.py` | 6441 |
| `PUT` | `/items/{cookie_id}/{item_id}/multi-quantity-delivery` | `update_item_multi_quantity_delivery` | `reply_server.py` | 7951 |
| `PUT` | `/items/{cookie_id}/{item_id}/multi-spec` | `update_item_multi_spec` | `reply_server.py` | 7931 |
| `POST` | `/upload-image` | `upload_image` | `reply_server.py` | 5580 |

## 通知接口

- 接口数量: 17

| Method | Path | Handler | Source | Line |
|---|---|---|---|---:|
| `GET` | `/message-notifications` | `get_all_message_notifications` | `reply_server.py` | 3915 |
| `DELETE` | `/message-notifications/account/{cid}` | `delete_account_notifications` | `reply_server.py` | 3979 |
| `GET` | `/message-notifications/{cid}` | `get_account_notifications` | `reply_server.py` | 3932 |
| `POST` | `/message-notifications/{cid}` | `set_message_notification` | `reply_server.py` | 3951 |
| `DELETE` | `/message-notifications/{notification_id}` | `delete_message_notification` | `reply_server.py` | 4000 |
| `GET` | `/notification-channels` | `get_notification_channels` | `reply_server.py` | 3829 |
| `POST` | `/notification-channels` | `create_notification_channel` | `reply_server.py` | 3840 |
| `DELETE` | `/notification-channels/{channel_id}` | `delete_notification_channel` | `reply_server.py` | 3896 |
| `GET` | `/notification-channels/{channel_id}` | `get_notification_channel` | `reply_server.py` | 3857 |
| `PUT` | `/notification-channels/{channel_id}` | `update_notification_channel` | `reply_server.py` | 3873 |
| `GET` | `/notification-templates` | `get_notification_templates` | `reply_server.py` | 4019 |
| `POST` | `/notification-templates/test` | `test_notification_template` | `reply_server.py` | 4035 |
| `GET` | `/notification-templates/{template_type}` | `get_notification_template` | `reply_server.py` | 4278 |
| `PUT` | `/notification-templates/{template_type}` | `update_notification_template` | `reply_server.py` | 4307 |
| `GET` | `/notification-templates/{template_type}/default` | `get_default_notification_template` | `reply_server.py` | 4358 |
| `POST` | `/notification-templates/{template_type}/reset` | `reset_notification_template` | `reply_server.py` | 4337 |
| `POST` | `/send-message` | `send_message_api` | `reply_server.py` | 1939 |

## 管理接口

- 接口数量: 51

| Method | Path | Handler | Source | Line |
|---|---|---|---|---:|
| `GET` | `/admin` | `admin_page` | `reply_server.py` | 1005 |
| `GET` | `/admin/backup/download` | `download_database_backup` | `reply_server.py` | 7555 |
| `GET` | `/admin/backup/list` | `list_backup_files` | `reply_server.py` | 7702 |
| `POST` | `/admin/backup/upload` | `upload_database_backup` | `reply_server.py` | 7592 |
| `GET` | `/admin/cookies` | `get_admin_cookies` | `reply_server.py` | 7149 |
| `DELETE` | `/admin/data/{table_name}` | `clear_table_data` | `reply_server.py` | 7888 |
| `GET` | `/admin/data/{table_name}` | `get_table_data` | `reply_server.py` | 7746 |
| `GET` | `/admin/data/{table_name}/export` | `export_table_data` | `reply_server.py` | 7783 |
| `DELETE` | `/admin/data/{table_name}/{record_id}` | `delete_table_record` | `reply_server.py` | 7848 |
| `GET` | `/admin/log-files` | `list_log_files` | `reply_server.py` | 7262 |
| `GET` | `/admin/logs` | `get_system_logs` | `reply_server.py` | 7198 |
| `GET` | `/admin/logs/export` | `export_log_file` | `reply_server.py` | 7304 |
| `GET` | `/admin/risk-control-logs` | `get_admin_risk_control_logs` | `reply_server.py` | 7110 |
| `DELETE` | `/admin/risk-control-logs/{log_id}` | `delete_risk_control_log` | `reply_server.py` | 6797 |
| `POST` | `/admin/security/blacklist-ip/{ip}` | `add_ip_to_blacklist` | `reply_server.py` | 1645 |
| `POST` | `/admin/security/unblock-ip/{ip}` | `unblock_ip` | `reply_server.py` | 1609 |
| `POST` | `/admin/security/unlock-user/{username}` | `unlock_user` | `reply_server.py` | 1633 |
| `POST` | `/admin/security/update-config` | `update_brute_force_config` | `reply_server.py` | 1653 |
| `GET` | `/admin/stats` | `get_system_stats` | `reply_server.py` | 7355 |
| `GET` | `/admin/users` | `get_all_users` | `reply_server.py` | 7011 |
| `DELETE` | `/admin/users/{user_id}` | `delete_user` | `reply_server.py` | 7040 |
| `PUT` | `/admin/users/{user_id}/admin-status` | `update_user_admin_status` | `reply_server.py` | 7072 |
| `POST` | `/api/update/apply` | `apply_updates` | `reply_server.py` | 8619 |
| `GET` | `/api/update/check` | `check_for_updates` | `reply_server.py` | 8543 |
| `POST` | `/api/update/cleanup-backups` | `cleanup_old_backups` | `reply_server.py` | 8724 |
| `GET` | `/api/update/file-changes` | `get_file_changes` | `reply_server.py` | 8757 |
| `GET` | `/api/update/local-hashes` | `get_local_file_hashes` | `reply_server.py` | 8690 |
| `GET` | `/api/update/progress` | `get_update_progress` | `reply_server.py` | 8657 |
| `POST` | `/api/update/restart` | `restart_application` | `reply_server.py` | 8860 |
| `POST` | `/api/update/save-hashes` | `save_current_hashes` | `reply_server.py` | 8787 |
| `GET` | `/api/update/saved-hashes` | `get_saved_hashes` | `reply_server.py` | 8819 |
| `GET` | `/backup/export` | `export_backup` | `reply_server.py` | 6134 |
| `POST` | `/backup/import` | `import_backup` | `reply_server.py` | 6160 |
| `PUT` | `/cookies/{cid}/status` | `update_cookie_status` | `reply_server.py` | 3700 |
| `GET` | `/health` | `health_check` | `reply_server.py` | 837 |
| `GET` | `/logs` | `get_logs` | `reply_server.py` | 6737 |
| `POST` | `/logs/clear` | `clear_logs` | `reply_server.py` | 6833 |
| `GET` | `/logs/stats` | `get_log_stats` | `reply_server.py` | 6820 |
| `GET` | `/risk-control-logs` | `get_risk_control_logs` | `reply_server.py` | 6753 |
| `GET` | `/scheduled-tasks` | `list_scheduled_tasks` | `reply_server.py` | 9032 |
| `POST` | `/scheduled-tasks` | `create_scheduled_task` | `reply_server.py` | 8972 |
| `DELETE` | `/scheduled-tasks/{task_id}` | `delete_scheduled_task` | `reply_server.py` | 9105 |
| `PUT` | `/scheduled-tasks/{task_id}` | `update_scheduled_task` | `reply_server.py` | 9043 |
| `PUT` | `/scheduled-tasks/{task_id}/toggle` | `toggle_scheduled_task` | `reply_server.py` | 9124 |
| `GET` | `/status/{session_id}` | `get_captcha_status` | `api_captcha_remote.py` | 252 |
| `GET` | `/system-settings` | `get_system_settings` | `reply_server.py` | 4379 |
| `PUT` | `/system-settings/{key}` | `update_system_setting` | `reply_server.py` | 4396 |
| `POST` | `/system/reload-cache` | `reload_cache` | `reply_server.py` | 6197 |
| `GET` | `/user-settings` | `get_user_settings` | `reply_server.py` | 6961 |
| `GET` | `/user-settings/{key}` | `get_user_setting` | `reply_server.py` | 6994 |
| `PUT` | `/user-settings/{key}` | `update_user_setting` | `reply_server.py` | 6972 |

## 未分组接口

- 接口数量: 69

| Method | Path | Handler | Source | Line |
|---|---|---|---|---:|
| `GET` | `/` | `root` | `reply_server.py` | 885 |
| `POST` | `/accounts/{cid}/polish-items` | `polish_account_items` | `reply_server.py` | 8919 |
| `GET` | `/ai-config-presets` | `list_ai_config_presets` | `reply_server.py` | 6624 |
| `POST` | `/ai-config-presets` | `save_ai_config_preset` | `reply_server.py` | 6637 |
| `DELETE` | `/ai-config-presets/{preset_id}` | `delete_ai_config_preset` | `reply_server.py` | 6669 |
| `GET` | `/ai-reply-settings` | `get_all_ai_reply_settings` | `reply_server.py` | 6606 |
| `GET` | `/ai-reply-settings/{cookie_id}` | `get_ai_reply_settings` | `reply_server.py` | 6547 |
| `PUT` | `/ai-reply-settings/{cookie_id}` | `update_ai_reply_settings` | `reply_server.py` | 6568 |
| `POST` | `/ai-reply-test/{cookie_id}` | `test_ai_reply` | `reply_server.py` | 6689 |
| `GET` | `/cards` | `get_cards` | `reply_server.py` | 5705 |
| `POST` | `/cards` | `create_card` | `reply_server.py` | 5717 |
| `DELETE` | `/cards/{card_id}` | `delete_card` | `reply_server.py` | 6098 |
| `GET` | `/cards/{card_id}` | `get_card` | `reply_server.py` | 5783 |
| `PUT` | `/cards/{card_id}` | `update_card` | `reply_server.py` | 5798 |
| `PUT` | `/cards/{card_id}/image` | `update_card_with_image` | `reply_server.py` | 5846 |
| `POST` | `/change-admin-password` | `change_admin_password` | `reply_server.py` | 1678 |
| `POST` | `/check_completion` | `check_completion` | `api_captcha_remote.py` | 230 |
| `GET` | `/control` | `captcha_control_page` | `api_captcha_remote.py` | 279 |
| `GET` | `/control/{session_id}` | `captcha_control_page_with_session` | `api_captcha_remote.py` | 303 |
| `POST` | `/cookie/{cid}/account-info` | `update_cookie_account_info` | `reply_server.py` | 2273 |
| `GET` | `/cookie/{cid}/details` | `get_cookie_account_details` | `reply_server.py` | 2318 |
| `GET` | `/cookie/{cid}/proxy` | `get_cookie_proxy_config` | `reply_server.py` | 2366 |
| `POST` | `/cookie/{cid}/proxy` | `update_cookie_proxy_config` | `reply_server.py` | 2399 |
| `GET` | `/cookies` | `list_cookies` | `reply_server.py` | 2144 |
| `POST` | `/cookies` | `add_cookie` | `reply_server.py` | 2193 |
| `GET` | `/cookies/check` | `check_valid_cookies` | `reply_server.py` | 6296 |
| `GET` | `/cookies/details` | `get_cookies_details` | `reply_server.py` | 2156 |
| `DELETE` | `/cookies/{cid}` | `remove_cookie` | `reply_server.py` | 4590 |
| `PUT` | `/cookies/{cid}` | `update_cookie` | `reply_server.py` | 2227 |
| `GET` | `/cookies/{cid}/auto-comment` | `get_auto_comment` | `reply_server.py` | 4731 |
| `PUT` | `/cookies/{cid}/auto-comment` | `update_auto_comment` | `reply_server.py` | 4701 |
| `GET` | `/cookies/{cid}/auto-confirm` | `get_auto_confirm` | `reply_server.py` | 4673 |
| `PUT` | `/cookies/{cid}/auto-confirm` | `update_auto_confirm` | `reply_server.py` | 4639 |
| `GET` | `/cookies/{cid}/comment-templates` | `get_comment_templates` | `reply_server.py` | 4757 |
| `POST` | `/cookies/{cid}/comment-templates` | `add_comment_template` | `reply_server.py` | 4782 |
| `DELETE` | `/cookies/{cid}/comment-templates/{template_id}` | `delete_comment_template` | `reply_server.py` | 4849 |
| `PUT` | `/cookies/{cid}/comment-templates/{template_id}` | `update_comment_template` | `reply_server.py` | 4816 |
| `PUT` | `/cookies/{cid}/comment-templates/{template_id}/activate` | `activate_comment_template` | `reply_server.py` | 4877 |
| `GET` | `/cookies/{cid}/pause-duration` | `get_cookie_pause_duration` | `reply_server.py` | 4998 |
| `PUT` | `/cookies/{cid}/pause-duration` | `update_cookie_pause_duration` | `reply_server.py` | 4964 |
| `GET` | `/cookies/{cid}/remark` | `get_cookie_remark` | `reply_server.py` | 4935 |
| `PUT` | `/cookies/{cid}/remark` | `update_cookie_remark` | `reply_server.py` | 4905 |
| `GET` | `/debug/keywords-table-info` | `debug_keywords_table_info` | `reply_server.py` | 5676 |
| `GET` | `/default-replies` | `get_all_default_replies` | `reply_server.py` | 3767 |
| `DELETE` | `/default-replies/{cid}` | `delete_default_reply` | `reply_server.py` | 3784 |
| `GET` | `/default-replies/{cid}` | `get_default_reply` | `reply_server.py` | 3724 |
| `PUT` | `/default-replies/{cid}` | `update_default_reply` | `reply_server.py` | 3747 |
| `POST` | `/default-replies/{cid}/clear-records` | `clear_default_reply_records` | `reply_server.py` | 3807 |
| `DELETE` | `/face-verification/screenshot/{account_id}` | `delete_account_face_verification_screenshot` | `reply_server.py` | 3152 |
| `GET` | `/face-verification/screenshot/{account_id}` | `get_account_face_verification_screenshot` | `reply_server.py` | 3075 |
| `POST` | `/generate-captcha` | `generate_captcha` | `reply_server.py` | 1702 |
| `GET` | `/keywords-export/{cid}` | `export_keywords` | `reply_server.py` | 5242 |
| `POST` | `/keywords-import/{cid}` | `import_keywords` | `reply_server.py` | 5329 |
| `GET` | `/keywords-with-item-id/{cid}` | `get_keywords_with_item_id` | `reply_server.py` | 5062 |
| `POST` | `/keywords-with-item-id/{cid}` | `update_keywords_with_item_id` | `reply_server.py` | 5116 |
| `GET` | `/keywords-with-type/{cid}` | `get_keywords_with_type` | `reply_server.py` | 5618 |
| `GET` | `/keywords/{cid}` | `get_keywords` | `reply_server.py` | 5033 |
| `POST` | `/keywords/{cid}` | `update_keywords` | `reply_server.py` | 5094 |
| `POST` | `/keywords/{cid}/image` | `add_image_keyword` | `reply_server.py` | 5420 |
| `POST` | `/keywords/{cid}/image-batch` | `add_image_keyword_batch` | `reply_server.py` | 5500 |
| `DELETE` | `/keywords/{cid}/{index}` | `delete_keyword_by_index` | `reply_server.py` | 5637 |
| `POST` | `/mouse_event` | `handle_mouse_event` | `api_captcha_remote.py` | 208 |
| `PUT` | `/registration-settings` | `update_registration_settings` | `reply_server.py` | 4474 |
| `GET` | `/registration-status` | `get_registration_status` | `reply_server.py` | 4418 |
| `GET` | `/screenshot/{session_id}` | `get_screenshot` | `api_captcha_remote.py` | 197 |
| `DELETE` | `/session/{session_id}` | `close_session` | `api_captcha_remote.py` | 241 |
| `GET` | `/session/{session_id}` | `get_session_info` | `api_captcha_remote.py` | 180 |
| `GET` | `/sessions` | `get_active_sessions` | `api_captcha_remote.py` | 163 |
| `POST` | `/xianyu/reply` | `xianyu_reply` | `reply_server.py` | 2051 |

## 使用建议

1. 日常排障先看登录与管理接口，确认认证、健康检查、配置状态是否正常。
2. 业务联调时按“商品 -> 订单 -> 通知”链路逐段验证。
3. 新增接口后先更新 `API_INTERFACE_ANALYSIS.md`，再重新生成本分组文档。

## 重生成命令

```bash
python tools/generate_grouped_api_architecture.py
```

> 当前未分组接口数量: 69（通常为基础路由、兼容接口或桥接工具接口）

