# Python 函数与类目录

- 生成时间: 2026-03-28 01:02:59
- Python 文件数: 28
- 函数/方法总数: 1167
- 类总数: 93

> 说明：该目录覆盖仓库内所有被 git 跟踪的 `.py` 文件（含测试与独立发布器子模块）。

## `Start.py`

- 模块说明: 项目启动入口：
- 类数量: 0
- 函数/方法数量: 6

### 函数/方法

- `_setup_console_encoding()` (sync, L14-L51) | 装饰器: - | 说明: 设置控制台编码为UTF-8，避免Windows GBK编码问题
- `_migrate_database_files_early()` (sync, L63-L137) | 装饰器: - | 说明: 在启动前检查并迁移数据库文件到data目录（使用print，因为logger还未初始化）
- `_check_and_install_playwright()` (sync, L147-L413) | 装饰器: - | 说明: 检查Playwright浏览器是否存在，如果不存在则自动安装
- `_start_api_server()` (sync, L445-L484) | 装饰器: - | 说明: 后台线程启动 FastAPI 服务
- `load_keywords_file(path)` (sync, L489-L509) | 装饰器: - | 说明: 从文件读取关键字 -> [(keyword, reply)]
- `main()` (async, L512-L579) | 装饰器: - | 说明: -

## `XianyuAutoAsync.py`

- 模块说明: 无模块级docstring
- 类数量: 5
- 函数/方法数量: 222

### 类

- `_DummyChildWatcher` (L33-L42) | 基类: `-` | 方法数: 8 | 说明: Docker环境下的虚拟子进程监视器
- `_DockerEventLoopPolicy` (L45-L48) | 基类: `asyncio.DefaultEventLoopPolicy` | 方法数: 1 | 说明: Docker环境下的自定义事件循环策略
- `ConnectionState` (L91-L98) | 基类: `Enum` | 方法数: 0 | 说明: WebSocket连接状态枚举
- `AutoReplyPauseManager` (L101-L163) | 基类: `-` | 方法数: 5 | 说明: 自动回复暂停管理器
- `XianyuLive` (L200-L12902) | 基类: `-` | 方法数: 188 | 说明: -

### 函数/方法

- `_DummyChildWatcher.__enter__(self)` (sync, L35-L35) | 装饰器: - | 说明: -
- `_DummyChildWatcher.__exit__(self, *args)` (sync, L36-L36) | 装饰器: - | 说明: -
- `_DummyChildWatcher.is_active(self)` (sync, L37-L37) | 装饰器: - | 说明: -
- `_DummyChildWatcher.add_child_handler(self, *args, **kwargs)` (sync, L38-L38) | 装饰器: - | 说明: -
- `_DummyChildWatcher.remove_child_handler(self, *args, **kwargs)` (sync, L39-L39) | 装饰器: - | 说明: -
- `_DummyChildWatcher.attach_loop(self, *args, **kwargs)` (sync, L40-L40) | 装饰器: - | 说明: -
- `_DummyChildWatcher.close(self)` (sync, L41-L41) | 装饰器: - | 说明: -
- `_DummyChildWatcher.__del__(self)` (sync, L42-L42) | 装饰器: - | 说明: -
- `_DockerEventLoopPolicy.get_child_watcher(self)` (sync, L47-L48) | 装饰器: - | 说明: -
- `_is_docker_env()` (sync, L51-L53) | 装饰器: - | 说明: 检测是否在Docker环境中运行
- `_start_playwright_safe(cookie_id=...)` (async, L56-L88) | 装饰器: - | 说明: 安全启动Playwright，兼容Docker环境
- `AutoReplyPauseManager.__init__(self)` (sync, L103-L105) | 装饰器: - | 说明: -
- `AutoReplyPauseManager.pause_chat(self, chat_id, cookie_id)` (sync, L107-L128) | 装饰器: - | 说明: 暂停指定chat_id的自动回复，使用账号特定的暂停时间
- `AutoReplyPauseManager.is_chat_paused(self, chat_id)` (sync, L130-L143) | 装饰器: - | 说明: 检查指定chat_id是否处于暂停状态
- `AutoReplyPauseManager.get_remaining_pause_time(self, chat_id)` (sync, L145-L154) | 装饰器: - | 说明: 获取指定chat_id剩余暂停时间（秒）
- `AutoReplyPauseManager.cleanup_expired_pauses(self)` (sync, L156-L163) | 装饰器: - | 说明: 清理已过期的暂停记录
- `log_captcha_event(cookie_id, event_type, success=..., details=...)` (sync, L169-L196) | 装饰器: - | 说明: 简单记录滑块验证事件到txt文件
- `XianyuLive._cleanup_qr_prewarmed_tokens(cls)` (sync, L232-L241) | 装饰器: `classmethod` | 说明: 清理过期的扫码预热token缓存
- `XianyuLive.cache_qr_prewarmed_token(cls, cookie_id, token)` (sync, L244-L252) | 装饰器: `classmethod` | 说明: 缓存扫码登录预热好的token，供后续正式实例直接复用
- `XianyuLive.pop_qr_prewarmed_token(cls, cookie_id)` (sync, L255-L265) | 装饰器: `classmethod` | 说明: 弹出扫码登录预热token，过期则忽略
- `XianyuLive.clear_qr_prewarmed_token(cls, cookie_id)` (sync, L268-L272) | 装饰器: `classmethod` | 说明: 清理指定账号的扫码预热token缓存
- `XianyuLive._safe_str(self, e)` (sync, L274-L282) | 装饰器: - | 说明: 安全地将异常转换为字符串
- `XianyuLive._mask_secret_value(self, value, head=..., tail=...)` (sync, L284-L290) | 装饰器: - | 说明: -
- `XianyuLive._summarize_cookie_string(self, cookie_string)` (sync, L292-L311) | 装饰器: - | 说明: -
- `XianyuLive._extract_cookie_value(cookie_info)` (sync, L314-L323) | 装饰器: `staticmethod` | 说明: 兼容不同调用方返回字段名，提取cookie字符串
- `XianyuLive._load_proxy_config(self)` (sync, L325-L338) | 装饰器: - | 说明: 从数据库加载当前账号的代理配置
- `XianyuLive._get_proxy_url(self)` (sync, L340-L366) | 装饰器: - | 说明: 根据代理配置生成代理URL
- `XianyuLive._set_connection_state(self, new_state, reason=...)` (sync, L368-L388) | 装饰器: - | 说明: 设置连接状态并记录日志
- `XianyuLive._interruptible_sleep(self, duration)` (async, L390-L407) | 装饰器: - | 说明: 可中断的sleep，将长时间sleep拆分成多个短时间sleep，以便及时响应取消信号
- `XianyuLive._reset_background_tasks(self)` (sync, L409-L451) | 装饰器: - | 说明: 直接重置后台任务引用，不等待取消（用于快速重连）
- `XianyuLive._cancel_background_tasks(self)` (async, L453-L624) | 装饰器: - | 说明: 取消并清理所有后台任务（保留此方法用于程序退出时的完整清理）
- `XianyuLive._calculate_retry_delay(self, error_msg)` (sync, L626-L638) | 装饰器: - | 说明: 根据错误类型和失败次数计算重试延迟
- `XianyuLive._cleanup_instance_caches(self)` (sync, L640-L688) | 装饰器: - | 说明: 清理实例级别的缓存，防止内存泄漏
- `XianyuLive._cleanup_playwright_cache(self)` (async, L690-L739) | 装饰器: - | 说明: 清理Playwright浏览器临时文件和缓存（Docker环境专用）
- `XianyuLive._cleanup_old_logs(self, retention_days=...)` (async, L741-L799) | 装饰器: - | 说明: 清理过期的日志文件
- `XianyuLive.__init__(self, cookies_str=..., cookie_id=..., user_id=...)` (sync, L801-L965) | 装饰器: - | 说明: 初始化闲鱼直播类
- `XianyuLive.message_debounce_delay(self)` (sync, L968-L975) | 装饰器: `property` | 说明: 动态从数据库读取防抖延迟配置，修改后无需重启
- `XianyuLive._init_order_status_handler(self)` (sync, L977-L986) | 装饰器: - | 说明: 初始化订单状态处理器
- `XianyuLive._register_instance(self)` (sync, L988-L995) | 装饰器: - | 说明: 注册当前实例到类级别字典
- `XianyuLive._unregister_instance(self)` (sync, L997-L1004) | 装饰器: - | 说明: 从类级别字典中注销当前实例
- `XianyuLive.get_instance(cls, cookie_id)` (sync, L1007-L1009) | 装饰器: `classmethod` | 说明: 获取指定cookie_id的XianyuLive实例
- `XianyuLive.get_all_instances(cls)` (sync, L1012-L1014) | 装饰器: `classmethod` | 说明: 获取所有活跃的XianyuLive实例
- `XianyuLive.get_instance_count(cls)` (sync, L1017-L1019) | 装饰器: `classmethod` | 说明: 获取当前活跃实例数量
- `XianyuLive._create_tracked_task(self, coro)` (sync, L1021-L1026) | 装饰器: - | 说明: 创建并追踪后台任务，确保异常不会被静默忽略
- `XianyuLive._sanitize_buyer_nick(self, candidate, *, source=..., message_meta=..., log_prefix=...)` (sync, L1028-L1077) | 装饰器: - | 说明: 过滤系统/营销文案，避免污染订单买家昵称。
- `XianyuLive._resolve_delivery_log_buyer_nick(self, buyer_nick=..., *, order_id=..., buyer_id=..., log_prefix=...)` (sync, L1079-L1125) | 装饰器: - | 说明: 为发货日志优先选择可信的买家昵称，避免写入系统卡片标题。
- `XianyuLive._lookup_delivery_order_by_sid(self, sid, *, minutes=..., log_prefix=...)` (sync, L1127-L1205) | 装饰器: - | 说明: 根据 sid 查找简化发货对应订单，并区分是否已处理/已关闭。
- `XianyuLive._refresh_sid_lookup_if_needed(self, sid, sid_lookup, *, item_id=..., buyer_id=..., minutes=..., allow_bargain_ready=..., log_prefix=...)` (async, L1207-L1277) | 装饰器: - | 说明: sid 命中未就绪订单时，强刷详情后再判定一次。
- `XianyuLive._ensure_item_owned_by_current_account(self, item_id, *, log_prefix=..., page_size=..., max_pages=...)` (async, L1279-L1309) | 装饰器: - | 说明: 优先查本地缓存，未命中时刷新在售商品列表进行归属校验。
- `XianyuLive._is_trustworthy_buyer_id(buyer_id)` (sync, L1315-L1320) | 装饰器: `staticmethod` | 说明: 判断 buyer_id 是否可信，用于防串单校验。
- `XianyuLive._extract_order_message_context(self, message, msg_id=...)` (sync, L1322-L1413) | 装饰器: - | 说明: 从订单相关消息中提取买家、会话和商品信息。
- `XianyuLive._preload_basic_order_info(self, order_id, item_id=..., buyer_id=..., sid=..., buyer_nick=...)` (sync, L1415-L1464) | 装饰器: - | 说明: 在详情抓取前先落基础订单，避免详情超时导致整单丢失。
- `XianyuLive._retry_order_detail_after_delay(self, order_id, item_id=..., buyer_id=..., sid=..., buyer_nick=..., delay_seconds=...)` (async, L1466-L1493) | 装饰器: - | 说明: 订单详情首次抓取失败后，后台延迟补抓一次。
- `XianyuLive._schedule_order_detail_retry(self, order_id, item_id=..., buyer_id=..., sid=..., buyer_nick=..., delay_seconds=...)` (sync, L1495-L1514) | 装饰器: - | 说明: 调度订单详情补抓任务，避免同一订单重复创建补抓。
- `XianyuLive._get_message_priority(self, message_data)` (sync, L1518-L1563) | 装饰器: - | 说明: 根据消息类型确定优先级
- `XianyuLive._enqueue_message(self, message_data, websocket, msg_id=...)` (async, L1565-L1614) | 装饰器: - | 说明: 将消息放入优先级队列
- `XianyuLive._message_worker(self, worker_id)` (async, L1616-L1681) | 装饰器: - | 说明: 消息处理工作协程
- `XianyuLive._start_message_queue_workers(self)` (async, L1683-L1700) | 装饰器: - | 说明: 启动消息队列工作协程
- `XianyuLive._stop_message_queue_workers(self)` (async, L1702-L1716) | 装饰器: - | 说明: 停止消息队列工作协程
- `XianyuLive._queue_stats_monitor(self)` (async, L1718-L1757) | 装饰器: - | 说明: 定期输出队列统计信息
- `XianyuLive.is_auto_confirm_enabled(self)` (sync, L1759-L1766) | 装饰器: - | 说明: 检查当前账号是否启用自动确认发货
- `XianyuLive.is_auto_comment_enabled(self)` (sync, L1768-L1775) | 装饰器: - | 说明: 检查当前账号是否启用自动好评
- `XianyuLive.handle_auto_comment(self, message, msg_time, msg_id=...)` (async, L1777-L1819) | 装饰器: - | 说明: 处理自动好评
- `XianyuLive._extract_order_id_for_comment(self, message)` (sync, L1821-L1831) | 装饰器: - | 说明: 从评价提醒消息中提取订单ID
- `XianyuLive._call_comment_api(self, order_id, comment)` (async, L1833-L1882) | 装饰器: - | 说明: 调用好评接口
- `XianyuLive.can_auto_delivery(self, order_id)` (sync, L1884-L1897) | 装饰器: - | 说明: 检查是否可以进行自动发货（防重复发货）- 基于订单ID
- `XianyuLive.mark_delivery_sent(self, order_id, context=...)` (sync, L1899-L1925) | 装饰器: - | 说明: 标记订单已发货
- `XianyuLive._activate_delivery_lock(self, lock_key, delay_minutes=...)` (sync, L1927-L1943) | 装饰器: - | 说明: 在发货成功后激活订单延迟锁，避免重复发货。
- `XianyuLive._record_delivery_log(self, order_id=..., item_id=..., buyer_id=..., buyer_nick=..., status=..., reason=..., channel=..., rule_meta=...)` (sync, L1945-L1978) | 装饰器: - | 说明: 记录真实发货事件日志（成功/失败）。
- `XianyuLive._format_delivery_log_reason(self, reason=..., rule_meta=...)` (sync, L1980-L2006) | 装饰器: - | 说明: 将规格模式上下文拼接到发货日志原因中，便于后续排查。
- `XianyuLive._finalize_delivery_after_send(self, delivery_meta=..., order_id=..., item_id=..., skip_confirm=...)` (async, L2008-L2084) | 装饰器: - | 说明: 在消息发送成功后提交发货副作用：消费卡密、更新计数、确认发货。
- `XianyuLive._mark_data_reservation_sent_if_needed(self, delivery_meta=...)` (sync, L2086-L2093) | 装饰器: - | 说明: -
- `XianyuLive._release_data_reservation_if_needed(self, delivery_meta=..., error=...)` (sync, L2095-L2102) | 装饰器: - | 说明: -
- `XianyuLive._get_pending_delivery_finalization_meta(self, order_id, delivery_unit_index=...)` (sync, L2104-L2116) | 装饰器: - | 说明: -
- `XianyuLive._persist_delivery_finalization_state(self, order_id, item_id, buyer_id, delivery_meta=..., channel=..., status=..., last_error=...)` (sync, L2118-L2137) | 装饰器: - | 说明: -
- `XianyuLive._summarize_delivery_progress(self, order_id, expected_quantity=...)` (sync, L2139-L2155) | 装饰器: - | 说明: -
- `XianyuLive._resolve_external_order_status(self, current_status, incoming_status, source)` (sync, L2157-L2165) | 装饰器: - | 说明: -
- `XianyuLive._normalize_order_amount_text(self, value)` (sync, L2167-L2178) | 装饰器: - | 说明: -
- `XianyuLive._parse_order_amount_float(self, value)` (sync, L2180-L2187) | 装饰器: - | 说明: -
- `XianyuLive._has_bargain_success_evidence(self, order=...)` (sync, L2189-L2191) | 装饰器: - | 说明: -
- `XianyuLive._mark_order_bargain_flow(self, order_id, item_id=..., buyer_id=..., sid=..., *, apply_configured_price=..., success_detected=..., context=...)` (sync, L2193-L2238) | 装饰器: - | 说明: -
- `XianyuLive._apply_bargain_amount_override(self, order_id, item_id, amount, amount_source, existing_order=..., item_config=...)` (sync, L2240-L2269) | 装饰器: - | 说明: -
- `XianyuLive._resolve_delivery_progress_order_status(self, current_status, aggregate_status)` (sync, L2271-L2303) | 装饰器: - | 说明: -
- `XianyuLive._sync_order_delivery_progress(self, order_id, cookie_id, expected_quantity=..., context=...)` (sync, L2305-L2357) | 装饰器: - | 说明: -
- `XianyuLive._delayed_lock_release(self, lock_key, delay_minutes=...)` (async, L2359-L2390) | 装饰器: - | 说明: 延迟释放锁的异步任务
- `XianyuLive.is_lock_held(self, lock_key)` (sync, L2392-L2406) | 装饰器: - | 说明: 检查指定的锁是否仍在持有状态
- `XianyuLive.cleanup_expired_locks(self, max_age_hours=...)` (sync, L2408-L2470) | 装饰器: - | 说明: 清理过期的锁（包括自动发货锁和订单详情锁）
- `XianyuLive._get_order_status_priority(self, status)` (sync, L2472-L2487) | 装饰器: - | 说明: -
- `XianyuLive._has_delivery_progress_evidence(self, order_id)` (sync, L2489-L2506) | 装饰器: - | 说明: -
- `XianyuLive._reserve_order_detail_force_refresh(self, order_id, *, reason, log_prefix=..., cooldown_seconds=...)` (sync, L2508-L2532) | 装饰器: - | 说明: -
- `XianyuLive._should_force_refresh_after_status_signal(self, status_signal, current_status, order_id=...)` (sync, L2534-L2559) | 装饰器: - | 说明: -
- `XianyuLive._should_accept_order_detail_status_correction(self, current_status, incoming_status, incoming_source, *, force_refresh, order_id=...)` (sync, L2561-L2576) | 装饰器: - | 说明: -
- `XianyuLive._should_reject_order_detail_status_update(self, current_status, incoming_status, incoming_source, *, force_refresh)` (sync, L2578-L2590) | 装饰器: - | 说明: -
- `XianyuLive._maybe_force_refresh_order_detail_for_signal(self, order_id, *, item_id=..., buyer_id=..., sid=..., buyer_nick=..., status_signal=..., reason=..., delay_seconds=..., log_prefix=...)` (async, L2592-L2652) | 装饰器: - | 说明: -
- `XianyuLive._load_json_dict(self, raw_value)` (sync, L2655-L2665) | 装饰器: - | 说明: 安全解析 JSON 对象。
- `XianyuLive._extract_message_card_payload(self, message_1)` (sync, L2667-L2682) | 装饰器: - | 说明: 提取消息卡片 JSON 载荷。
- `XianyuLive._extract_message_button_text(self, message_1)` (sync, L2684-L2697) | 装饰器: - | 说明: 提取消息卡片按钮文本。
- `XianyuLive._extract_message_card_title(self, message_1)` (sync, L2699-L2711) | 装饰器: - | 说明: 提取消息卡片标题。
- `XianyuLive._classify_message_route(self, *, message, message_1, message_10, send_message)` (sync, L2713-L2883) | 装饰器: - | 说明: 将消息路由到订单状态、系统提示、特殊流程或真人聊天。
- `XianyuLive._classify_message_route._contains_any(markers)` (sync, L2838-L2839) | 装饰器: - | 说明: -
- `XianyuLive._is_auto_delivery_trigger(self, message)` (sync, L2885-L2901) | 装饰器: - | 说明: 检查消息是否为自动发货触发关键字
- `XianyuLive._extract_order_id_from_update_key(self, raw_text)` (sync, L2903-L2923) | 装饰器: - | 说明: -
- `XianyuLive._extract_order_id_from_candidate_text(self, raw_text, source=...)` (sync, L2925-L2953) | 装饰器: - | 说明: -
- `XianyuLive._collect_order_id_candidate_texts(self, data, root=...)` (sync, L2955-L2993) | 装饰器: - | 说明: -
- `XianyuLive._collect_order_id_candidate_texts.add_candidate(source, value)` (sync, L2959-L2976) | 装饰器: - | 说明: -
- `XianyuLive._collect_order_id_candidate_texts.walk_value(value, source)` (sync, L2978-L2990) | 装饰器: - | 说明: -
- `XianyuLive._extract_order_id(self, message, raw_message_data=...)` (sync, L2995-L3048) | 装饰器: - | 说明: 从消息中提取订单ID
- `XianyuLive._handle_simple_message_auto_delivery(self, websocket, order_id, item_id, user_id, chat_id, msg_time, msg_id)` (async, L3050-L3402) | 装饰器: - | 说明: 处理简化结构消息的自动发货逻辑
- `XianyuLive._handle_auto_delivery(self, websocket, message, send_user_name, send_user_id, item_id, chat_id, msg_time, message_data=...)` (async, L3404-L4012) | 装饰器: - | 说明: 统一处理自动发货逻辑
- `XianyuLive.refresh_token(self, captcha_retry_count=...)` (async, L4016-L4345) | 装饰器: - | 说明: 刷新token
- `XianyuLive._need_captcha_verification(self, res_json)` (sync, L4347-L4395) | 装饰器: - | 说明: 检查响应是否需要滑块验证
- `XianyuLive._handle_captcha_verification(self, res_json)` (async, L4397-L4610) | 装饰器: - | 说明: 处理滑块验证，返回新的cookies字符串
- `XianyuLive._update_cookies_and_restart(self, new_cookies_str)` (async, L4612-L4733) | 装饰器: - | 说明: 更新cookies并重启任务
- `XianyuLive.update_config_cookies(self)` (async, L4735-L4772) | 装饰器: - | 说明: 更新数据库中的cookies（不会覆盖账号密码等其他字段）
- `XianyuLive._try_password_login_refresh(self, trigger_reason=...)` (async, L4774-L4934) | 装饰器: - | 说明: 尝试通过密码登录刷新Cookie并重启实例
- `XianyuLive._try_password_login_refresh.notification_callback_wrapper(message, screenshot_path=..., verification_url=...)` (async, L4851-L4859) | 装饰器: - | 说明: 通知回调包装函数，支持接收截图路径和验证链接
- `XianyuLive._verify_cookie_validity(self)` (async, L4936-L5110) | 装饰器: - | 说明: 验证Cookie的有效性，通过实际调用API测试
- `XianyuLive._restart_instance(self)` (async, L5112-L5170) | 装饰器: - | 说明: 重启XianyuLive实例
- `XianyuLive._restart_instance.trigger_restart()` (sync, L5136-L5150) | 装饰器: - | 说明: 在后台线程中触发重启，不阻塞当前任务
- `XianyuLive.save_item_info_to_db(self, item_id, item_detail=..., item_title=...)` (async, L5172-L5209) | 装饰器: - | 说明: 保存商品信息到数据库
- `XianyuLive.save_item_detail_only(self, item_id, item_detail)` (async, L5211-L5228) | 装饰器: - | 说明: 仅保存商品详情（不影响标题等基本信息）
- `XianyuLive.fetch_item_detail_from_api(self, item_id)` (async, L5230-L5280) | 装饰器: - | 说明: 获取商品详情（使用浏览器获取，支持24小时缓存）
- `XianyuLive._add_to_item_cache(self, item_id, detail)` (async, L5282-L5311) | 装饰器: - | 说明: 添加商品详情到缓存，实现LRU策略和大小限制
- `XianyuLive._cleanup_item_cache(cls)` (async, L5314-L5342) | 装饰器: `classmethod` | 说明: 清理过期的商品详情缓存
- `XianyuLive._fetch_item_detail_from_browser(self, item_id)` (async, L5344-L5498) | 装饰器: - | 说明: 使用浏览器获取商品详情
- `XianyuLive.save_items_list_to_db(self, items_list)` (async, L5501-L5598) | 装饰器: - | 说明: 批量保存商品列表信息到数据库（并发安全）
- `XianyuLive._fetch_missing_item_details(self, items_need_detail)` (async, L5600-L5666) | 装饰器: - | 说明: 批量获取缺失的商品详情
- `XianyuLive._fetch_missing_item_details.fetch_single_item_detail(item_info)` (async, L5623-L5649) | 装饰器: - | 说明: -
- `XianyuLive.get_item_info(self, item_id, retry_count=...)` (async, L5668-L5755) | 装饰器: - | 说明: 获取商品信息，自动处理token失效的情况
- `XianyuLive.extract_item_id_from_message(self, message)` (sync, L5757-L5848) | 装饰器: - | 说明: 从消息中提取商品ID的辅助方法
- `XianyuLive.extract_item_id_from_message.find_item_id_recursive(obj, path=...)` (sync, L5808-L5837) | 装饰器: - | 说明: -
- `XianyuLive.debug_message_structure(self, message, context=...)` (sync, L5850-L5869) | 装饰器: - | 说明: 调试消息结构的辅助方法
- `XianyuLive.get_default_reply(self, send_user_name, send_user_id, send_message, chat_id, item_id=...)` (async, L5871-L5947) | 装饰器: - | 说明: 获取默认回复内容，支持指定商品回复、变量替换和只回复一次功能
- `XianyuLive.get_keyword_reply(self, send_user_name, send_user_id, send_message, item_id=...)` (async, L5949-L6037) | 装饰器: - | 说明: 获取关键词匹配回复（支持商品ID优先匹配和图片类型）
- `XianyuLive._handle_image_keyword(self, keyword, image_url, send_user_name, send_user_id, send_message)` (async, L6039-L6082) | 装饰器: - | 说明: 处理图片类型关键词
- `XianyuLive._is_cdn_url(self, url)` (sync, L6084-L6110) | 装饰器: - | 说明: 检查URL是否是闲鱼CDN链接
- `XianyuLive._update_keyword_image_url(self, keyword, new_image_url)` (async, L6112-L6122) | 装饰器: - | 说明: 更新关键词的图片URL
- `XianyuLive._update_card_image_url(self, card_id, new_image_url)` (async, L6124-L6134) | 装饰器: - | 说明: 更新卡券的图片URL
- `XianyuLive.get_ai_reply(self, send_user_name, send_user_id, send_message, item_id, chat_id)` (async, L6136-L6187) | 装饰器: - | 说明: 获取AI回复
- `XianyuLive._parse_price(self, price_str)` (sync, L6189-L6198) | 装饰器: - | 说明: 解析价格字符串为数字
- `XianyuLive._get_notification_template(self, template_type)` (sync, L6200-L6265) | 装饰器: - | 说明: 获取通知模板，如果没有自定义模板则返回默认模板
- `XianyuLive._format_template(self, template, **kwargs)` (sync, L6267-L6275) | 装饰器: - | 说明: 格式化模板，将变量替换为实际值
- `XianyuLive.send_notification(self, send_user_name, send_user_id, send_message, item_id=..., chat_id=...)` (async, L6277-L6399) | 装饰器: - | 说明: 发送消息通知
- `XianyuLive._parse_notification_config(self, config)` (sync, L6401-L6409) | 装饰器: - | 说明: 解析通知配置数据
- `XianyuLive._send_qq_notification(self, config_data, message)` (async, L6411-L6457) | 装饰器: - | 说明: 发送QQ通知
- `XianyuLive._send_dingtalk_notification(self, config_data, message)` (async, L6459-L6504) | 装饰器: - | 说明: 发送钉钉通知
- `XianyuLive._send_feishu_notification(self, config_data, message)` (async, L6506-L6579) | 装饰器: - | 说明: 发送飞书通知
- `XianyuLive._send_bark_notification(self, config_data, message)` (async, L6581-L6657) | 装饰器: - | 说明: 发送Bark通知
- `XianyuLive._send_email_notification(self, config_data, message, attachment_path=...)` (async, L6659-L6790) | 装饰器: - | 说明: 发送邮件通知（支持附件）
- `XianyuLive._send_webhook_notification(self, config_data, message)` (async, L6792-L6841) | 装饰器: - | 说明: 发送Webhook通知
- `XianyuLive._send_wechat_notification(self, config_data, message)` (async, L6843-L6871) | 装饰器: - | 说明: 发送微信通知
- `XianyuLive._send_telegram_notification(self, config_data, message)` (async, L6873-L6903) | 装饰器: - | 说明: 发送Telegram通知
- `XianyuLive.send_token_refresh_notification(self, error_message, notification_type=..., chat_id=..., attachment_path=..., verification_url=...)` (async, L6905-L7090) | 装饰器: - | 说明: 发送Token刷新异常通知（带防重复机制，支持附件）
- `XianyuLive._is_normal_token_expiry(self, error_message)` (sync, L7092-L7116) | 装饰器: - | 说明: 检查是否是正常的令牌过期或其他不需要通知的情况
- `XianyuLive._is_token_related_error(self, error_message)` (sync, L7118-L7162) | 装饰器: - | 说明: 检查是否是Token相关的错误，需要使用3小时冷却时间
- `XianyuLive.send_delivery_failure_notification(self, send_user_name, send_user_id, item_id, error_message, chat_id=...)` (async, L7164-L7231) | 装饰器: - | 说明: 发送自动发货失败通知
- `XianyuLive.auto_confirm(self, order_id, item_id=..., retry_count=...)` (async, L7233-L7267) | 装饰器: - | 说明: 自动确认发货 - 使用加密模块，不包含延时处理（延时已在_auto_delivery中处理）
- `XianyuLive.auto_freeshipping(self, order_id, item_id, buyer_id, retry_count=...)` (async, L7269-L7290) | 装饰器: - | 说明: 自动免拼发货 - 使用解密模块
- `XianyuLive.fetch_order_detail_info(self, order_id, item_id=..., buyer_id=..., debug_headless=..., sid=..., force_refresh=..., buyer_nick=...)` (async, L7292-L7650) | 装饰器: - | 说明: 获取订单详情信息（使用独立的锁机制，不受延迟锁影响）
- `XianyuLive.fetch_order_detail_info._normalize_optional_text(value)` (sync, L7360-L7364) | 装饰器: - | 说明: -
- `XianyuLive.fetch_order_detail_info._normalize_amount_text(value)` (sync, L7366-L7373) | 装饰器: - | 说明: -
- `XianyuLive.fetch_order_detail_info._parse_amount_float(value)` (sync, L7375-L7382) | 装饰器: - | 说明: -
- `XianyuLive._auto_delivery(self, item_id, item_title=..., order_id=..., send_user_id=..., chat_id=..., send_user_name=..., include_meta=..., data_preview_index=..., delivery_unit_index=...)` (async, L7652-L8186) | 装饰器: - | 说明: 自动发货功能 - 匹配规则并准备发货内容，不直接提交副作用。
- `XianyuLive._auto_delivery.build_result(success, content=..., error=..., matched_rule=..., match_mode_value=..., delivery_steps_value=...)` (sync, L7660-L7702) | 装饰器: - | 说明: -
- `XianyuLive._auto_delivery._apply_spec_from_order_detail(order_detail_data)` (sync, L7777-L7785) | 装饰器: - | 说明: -
- `XianyuLive._auto_delivery._get_order_spec_mode()` (sync, L7787-L7795) | 装饰器: - | 说明: -
- `XianyuLive._auto_delivery._get_rule_spec_mode(rule)` (sync, L7797-L7810) | 装饰器: - | 说明: -
- `XianyuLive._process_delivery_content_with_description(self, delivery_content, card_description)` (sync, L8190-L8210) | 装饰器: - | 说明: 处理发货内容和备注信息，实现变量替换
- `XianyuLive._build_delivery_steps(self, delivery_content, card_description)` (sync, L8212-L8257) | 装饰器: - | 说明: 构建发货步骤，确保图片卡券和备注按正确顺序发送。
- `XianyuLive._build_delivery_steps.append_text_step(text)` (sync, L8223-L8226) | 装饰器: - | 说明: -
- `XianyuLive._build_delivery_steps.append_payload_step(payload)` (sync, L8228-L8234) | 装饰器: - | 说明: -
- `XianyuLive._send_delivery_steps(self, websocket, chat_id, user_id, delivery_steps, user_url=..., log_prefix=..., card_id=...)` (async, L8259-L8296) | 装饰器: - | 说明: 按顺序发送发货步骤，支持文本与图片混排。
- `XianyuLive._get_api_card_content(self, rule, order_id=..., item_id=..., buyer_id=..., spec_name=..., spec_value=..., retry_count=...)` (async, L8298-L8402) | 装饰器: - | 说明: 调用API获取卡券内容，支持动态参数替换和重试机制
- `XianyuLive._get_yifan_api_card_content(self, rule, order_id=..., item_id=..., buyer_id=..., chat_id=...)` (async, L8404-L8567) | 装饰器: - | 说明: 调用亦凡卡劵API获取内容
- `XianyuLive._call_yifan_api_with_account(self, rule, account, order_id=..., item_id=..., buyer_id=..., chat_id=...)` (async, L8569-L8678) | 装饰器: - | 说明: 使用确认的账号调用亦凡API
- `XianyuLive._ask_for_recharge_account(self, chat_id, buyer_id, rule, order_id=..., item_id=...)` (async, L8680-L8706) | 装饰器: - | 说明: 询问客户充值账号并设置等待状态（不阻塞）
- `XianyuLive._replace_api_dynamic_params(self, params, order_id=..., item_id=..., buyer_id=..., spec_name=..., spec_value=...)` (async, L8708-L8803) | 装饰器: - | 说明: 替换API请求参数中的动态参数
- `XianyuLive._recursive_replace_params(self, obj, param_mapping)` (sync, L8805-L8823) | 装饰器: - | 说明: 递归替换参数中的占位符
- `XianyuLive.token_refresh_loop(self)` (async, L8825-L8893) | 装饰器: - | 说明: Token刷新循环
- `XianyuLive.create_chat(self, ws, toid, item_id=...)` (async, L8895-L8916) | 装饰器: - | 说明: -
- `XianyuLive.send_msg(self, ws, cid, toid, text)` (async, L8918-L8962) | 装饰器: - | 说明: -
- `XianyuLive.init(self, ws)` (async, L8964-L9016) | 装饰器: - | 说明: -
- `XianyuLive.send_heartbeat(self, ws)` (async, L9018-L9039) | 装饰器: - | 说明: 发送心跳包
- `XianyuLive.heartbeat_loop(self, ws)` (async, L9041-L9090) | 装饰器: - | 说明: 心跳循环
- `XianyuLive.handle_heartbeat_response(self, message_data)` (async, L9092-L9101) | 装饰器: - | 说明: 处理心跳响应
- `XianyuLive.pause_cleanup_loop(self)` (async, L9103-L9213) | 装饰器: - | 说明: 定期清理过期的暂停记录、锁和缓存
- `XianyuLive.cookie_refresh_loop(self)` (async, L9216-L9270) | 装饰器: - | 说明: Cookie刷新定时任务 - 每小时执行一次
- `XianyuLive._execute_cookie_refresh(self, current_time)` (async, L9272-L9351) | 装饰器: - | 说明: 独立执行Cookie刷新任务，避免阻塞主循环
- `XianyuLive.enable_cookie_refresh(self, enabled=...)` (sync, L9355-L9359) | 装饰器: - | 说明: 启用或禁用Cookie刷新功能
- `XianyuLive.refresh_cookies_from_qr_login(self, qr_cookies_str, cookie_id=..., user_id=...)` (async, L9362-L9727) | 装饰器: - | 说明: 使用扫码登录获取的cookie访问指定界面获取真实cookie并存入数据库
- `XianyuLive._refresh_cookies_via_browser_page(self, current_cookies_str)` (async, L9729-L9960) | 装饰器: - | 说明: 使用当前cookie访问指定页面获取真实cookie并更新
- `XianyuLive.reset_qr_cookie_refresh_flag(self)` (sync, L9962-L9965) | 装饰器: - | 说明: 重置扫码登录Cookie刷新标志，允许立即执行_refresh_cookies_via_browser
- `XianyuLive.get_qr_cookie_refresh_remaining_time(self)` (sync, L9967-L9972) | 装饰器: - | 说明: 获取扫码登录Cookie刷新剩余冷却时间（秒）
- `XianyuLive._refresh_cookies_via_browser(self, triggered_by_refresh_token=...)` (async, L9974-L10273) | 装饰器: - | 说明: 通过浏览器访问指定页面刷新Cookie
- `XianyuLive._async_close_browser(self, browser, playwright)` (async, L10275-L10293) | 装饰器: - | 说明: 异步关闭：正常关闭，超时后强制关闭
- `XianyuLive._normal_close_resources(self, browser, playwright)` (async, L10295-L10335) | 装饰器: - | 说明: 正常关闭资源：浏览器+Playwright短超时关闭
- `XianyuLive._force_close_resources(self, browser, playwright)` (async, L10338-L10372) | 装饰器: - | 说明: 强制关闭资源：强制关闭浏览器+Playwright超时等待
- `XianyuLive.send_msg_once(self, toid, item_id, text)` (async, L10374-L10426) | 装饰器: - | 说明: 单次发送消息（创建新的WebSocket连接）
- `XianyuLive.send_delivery_steps_once(self, toid, item_id, delivery_steps)` (async, L10428-L10476) | 装饰器: - | 说明: 单次发送发货步骤（创建新的WebSocket连接）。
- `XianyuLive._handle_websocket_connection_steps(self, websocket, toid, item_id, delivery_steps)` (async, L10478-L10516) | 装饰器: - | 说明: 处理WebSocket连接的发货步骤发送逻辑。
- `XianyuLive._create_websocket_connection(self, headers)` (async, L10518-L10634) | 装饰器: - | 说明: 创建WebSocket连接，兼容不同版本的websockets库，支持代理配置
- `XianyuLive._handle_websocket_connection(self, websocket, toid, item_id, text)` (async, L10636-L10671) | 装饰器: - | 说明: 处理WebSocket连接的具体逻辑
- `XianyuLive.is_chat_message(self, message)` (sync, L10673-L10685) | 装饰器: - | 说明: 判断是否为用户聊天消息
- `XianyuLive.is_sync_package(self, message_data)` (sync, L10687-L10698) | 装饰器: - | 说明: 判断是否为同步包消息
- `XianyuLive.create_session(self)` (async, L10700-L10744) | 装饰器: - | 说明: 创建aiohttp session，支持代理配置
- `XianyuLive.close_session(self)` (async, L10746-L10750) | 装饰器: - | 说明: 关闭aiohttp session
- `XianyuLive.get_api_reply(self, msg_time, user_url, send_user_id, send_user_name, item_id, send_message, chat_id)` (async, L10752-L10801) | 装饰器: - | 说明: 调用API获取回复消息
- `XianyuLive._handle_message_with_semaphore(self, message_data, websocket, msg_id=...)` (async, L10803-L10813) | 装饰器: - | 说明: 带信号量的消息处理包装器，防止并发任务过多
- `XianyuLive._extract_message_id(self, message_data)` (sync, L10815-L10857) | 装饰器: - | 说明: 从消息数据中提取消息ID，用于去重
- `XianyuLive._schedule_debounced_reply(self, chat_id, message_data, websocket, send_user_name, send_user_id, send_message, item_id, msg_time)` (async, L10859-L11004) | 装饰器: - | 说明: 调度防抖回复：如果用户连续发送消息，等待用户停止发送后再回复最后一条消息
- `XianyuLive._schedule_debounced_reply.debounce_task()` (async, L10957-L11000) | 装饰器: - | 说明: -
- `XianyuLive._process_chat_message_reply(self, message_data, websocket, send_user_name, send_user_id, send_message, item_id, chat_id, msg_time)` (async, L11006-L11108) | 装饰器: - | 说明: 处理聊天消息的回复逻辑（从handle_message中提取出来的核心回复逻辑）
- `XianyuLive.handle_message(self, message_data, websocket, msg_id=...)` (async, L11110-L12106) | 装饰器: - | 说明: 处理所有类型的消息
- `XianyuLive.main(self)` (async, L12108-L12497) | 装饰器: - | 说明: 主程序入口
- `XianyuLive.get_item_list_info(self, page_number=..., page_size=..., retry_count=...)` (async, L12499-L12665) | 装饰器: - | 说明: 获取商品信息，自动处理token失效的情况
- `XianyuLive.get_all_items(self, page_size=..., max_pages=...)` (async, L12667-L12723) | 装饰器: - | 说明: 获取所有商品信息（自动分页）
- `XianyuLive._get_item_polish_module(self)` (sync, L12725-L12731) | 装饰器: - | 说明: -
- `XianyuLive.polish_item(self, item_id, retry_count=...)` (async, L12733-L12735) | 装饰器: - | 说明: 擦亮单个商品。
- `XianyuLive._polish_item_backup(self, item_id)` (async, L12737-L12739) | 装饰器: - | 说明: 使用备用API擦亮商品。
- `XianyuLive.polish_all_items(self)` (async, L12741-L12743) | 装饰器: - | 说明: 擦亮所有在售商品。
- `XianyuLive.send_image_msg(self, ws, cid, toid, image_url, width=..., height=..., card_id=...)` (async, L12745-L12866) | 装饰器: - | 说明: 发送图片消息
- `XianyuLive.send_image_from_file(self, ws, cid, toid, image_path)` (async, L12868-L12902) | 装饰器: - | 说明: 从本地文件发送图片

## `ai_reply_engine.py`

- 模块说明: AI回复引擎模块 - 统一意图识别与回复生成
- 类数量: 1
- 函数/方法数量: 20

### 类

- `AIReplyEngine` (L20-L623) | 基类: `-` | 方法数: 20 | 说明: AI回复引擎 - 统一意图识别与回复生成

### 函数/方法

- `AIReplyEngine.__init__(self)` (sync, L23-L27) | 装饰器: - | 说明: -
- `AIReplyEngine._init_default_prompts(self)` (sync, L29-L47) | 装饰器: - | 说明: 初始化默认提示词（用于构建统一提示词）
- `AIReplyEngine._resolve_api_type(self, settings)` (sync, L49-L60) | 装饰器: - | 说明: 根据设置解析实际的API类型（支持显式设置和自动检测）
- `AIReplyEngine._is_dashscope_app_api(self, settings)` (sync, L62-L65) | 装饰器: - | 说明: 判断是否为DashScope应用API（/apps/模式）
- `AIReplyEngine._is_gemini_api(self, settings)` (sync, L67-L70) | 装饰器: - | 说明: 判断是否为Gemini API
- `AIReplyEngine._build_unified_system_prompt(self, custom_prompts, settings)` (sync, L72-L115) | 装饰器: - | 说明: 构建统一的系统提示词
- `AIReplyEngine._call_dashscope_api(self, settings, messages, max_tokens=..., temperature=...)` (sync, L117-L168) | 装饰器: - | 说明: 调用DashScope API
- `AIReplyEngine._call_gemini_api(self, settings, messages, max_tokens=..., temperature=...)` (sync, L170-L237) | 装饰器: - | 说明: 调用Google Gemini REST API (v1beta)
- `AIReplyEngine._call_openai_chat_api(self, settings, messages, max_tokens=..., temperature=...)` (sync, L239-L266) | 装饰器: - | 说明: 调用OpenAI Chat Completions API（兼容OpenAI / Ollama / 其他兼容服务）
- `AIReplyEngine._call_openai_responses_api(self, settings, messages, max_tokens=..., temperature=...)` (sync, L268-L303) | 装饰器: - | 说明: 调用OpenAI Responses API
- `AIReplyEngine._call_anthropic_api(self, settings, messages, max_tokens=..., temperature=...)` (sync, L305-L345) | 装饰器: - | 说明: 调用Anthropic Claude Messages API
- `AIReplyEngine._call_azure_openai_api(self, settings, messages, max_tokens=..., temperature=...)` (sync, L347-L379) | 装饰器: - | 说明: 调用Azure OpenAI API
- `AIReplyEngine.is_ai_enabled(self, cookie_id)` (sync, L381-L384) | 装饰器: - | 说明: 检查指定账号是否启用AI回复
- `AIReplyEngine._get_chat_lock(self, chat_id)` (sync, L386-L391) | 装饰器: - | 说明: 获取指定chat_id的锁，如果不存在则创建
- `AIReplyEngine.generate_reply(self, message, item_info, chat_id, cookie_id, user_id, item_id, skip_wait=...)` (sync, L393-L520) | 装饰器: - | 说明: 生成AI回复 - 统一意图识别与回复生成
- `AIReplyEngine.generate_reply_async(self, message, item_info, chat_id, cookie_id, user_id, item_id, skip_wait=...)` (async, L522-L534) | 装饰器: - | 说明: 异步包装器：在独立线程池中执行同步的 `generate_reply`，并返回结果。
- `AIReplyEngine.get_conversation_context(self, chat_id, cookie_id, limit=...)` (sync, L536-L552) | 装饰器: - | 说明: 获取对话上下文
- `AIReplyEngine.save_conversation(self, chat_id, cookie_id, user_id, item_id, role, content, intent=...)` (sync, L554-L576) | 装饰器: - | 说明: 保存对话记录，返回创建时间
- `AIReplyEngine.get_conversation_rounds(self, chat_id, cookie_id)` (sync, L577-L591) | 装饰器: - | 说明: 获取对话轮数（用户消息数量）
- `AIReplyEngine._get_recent_user_messages(self, chat_id, cookie_id, seconds=...)` (sync, L593-L623) | 装饰器: - | 说明: 获取最近seconds秒内的所有用户消息（包含内容和时间戳）

## `api_captcha_remote.py`

- 模块说明: 刮刮乐远程控制 API 路由
- 类数量: 2
- 函数/方法数量: 10

### 类

- `MouseEvent` (L21-L26) | 基类: `BaseModel` | 方法数: 0 | 说明: 鼠标事件模型
- `SessionCheckRequest` (L29-L31) | 基类: `BaseModel` | 方法数: 0 | 说明: 会话检查请求

### 函数/方法

- `websocket_endpoint(websocket, session_id)` (async, L39-L155) | 装饰器: `router.websocket('/ws/{session_id}')` | 说明: WebSocket 连接用于实时传输截图和接收鼠标事件
- `get_active_sessions()` (async, L163-L176) | 装饰器: `router.get('/sessions')` | 说明: 获取所有活跃的验证会话
- `get_session_info(session_id)` (async, L180-L193) | 装饰器: `router.get('/session/{session_id}')` | 说明: 获取指定会话的信息
- `get_screenshot(session_id)` (async, L197-L204) | 装饰器: `router.get('/screenshot/{session_id}')` | 说明: 获取最新截图
- `handle_mouse_event(event)` (async, L208-L226) | 装饰器: `router.post('/mouse_event')` | 说明: 处理鼠标事件（HTTP方式，不推荐，建议使用WebSocket）
- `check_completion(request)` (async, L230-L237) | 装饰器: `router.post('/check_completion')` | 说明: 检查验证是否完成
- `close_session(session_id)` (async, L241-L244) | 装饰器: `router.delete('/session/{session_id}')` | 说明: 关闭会话
- `get_captcha_status(session_id)` (async, L252-L275) | 装饰器: `router.get('/status/{session_id}')` | 说明: 获取验证状态
- `captcha_control_page()` (async, L279-L299) | 装饰器: `router.get('/control', response_class=HTMLResponse)` | 说明: 返回滑块控制页面
- `captcha_control_page_with_session(session_id)` (async, L303-L317) | 装饰器: `router.get('/control/{session_id}', response_class=HTMLResponse)` | 说明: 返回带会话ID的滑块控制页面

## `auto_updater.py`

- 模块说明: 自动热更新模块
- 类数量: 6
- 函数/方法数量: 29

### 类

- `UpdateStatus` (L36-L44) | 基类: `Enum` | 方法数: 0 | 说明: 更新状态
- `FileUpdate` (L48-L56) | 基类: `-` | 方法数: 0 | 说明: 文件更新信息
- `DeletedFile` (L60-L64) | 基类: `-` | 方法数: 0 | 说明: 待删除文件信息
- `UpdateManifest` (L68-L76) | 基类: `-` | 方法数: 0 | 说明: 更新清单
- `UpdateProgress` (L80-L89) | 基类: `-` | 方法数: 0 | 说明: 更新进度
- `AutoUpdater` (L92-L967) | 基类: `-` | 方法数: 27 | 说明: 自动更新器

### 函数/方法

- `AutoUpdater.__init__(self, app_dir=..., update_server=..., github_owner=..., github_repo=..., github_token=..., current_version=...)` (sync, L140-L176) | 装饰器: - | 说明: 初始化更新器
- `AutoUpdater.add_progress_callback(self, callback)` (sync, L178-L180) | 装饰器: - | 说明: 添加进度回调
- `AutoUpdater._notify_progress(self)` (sync, L182-L188) | 装饰器: - | 说明: 通知进度更新
- `AutoUpdater._update_progress(self, **kwargs)` (sync, L190-L195) | 装饰器: - | 说明: 更新进度
- `AutoUpdater._calculate_file_md5(self, file_path)` (sync, L197-L206) | 装饰器: - | 说明: 计算文件MD5
- `AutoUpdater._is_excluded(self, path)` (sync, L208-L214) | 装饰器: - | 说明: 检查路径是否被排除
- `AutoUpdater._needs_restart(self, file_path)` (sync, L216-L219) | 装饰器: - | 说明: 检查文件更新是否需要重启
- `AutoUpdater.refresh_current_version(self)` (sync, L221-L239) | 装饰器: - | 说明: 从本地版本文件刷新当前版本号，避免长生命周期进程读到旧版本
- `AutoUpdater._build_request_headers(self, accept_json=...)` (sync, L241-L250) | 装饰器: - | 说明: 构建 GitHub 请求头
- `AutoUpdater._build_latest_release_url(self)` (sync, L252-L257) | 装饰器: - | 说明: 构建 GitHub 最新 release API 地址
- `AutoUpdater._build_raw_file_url(self, tag, relative_path)` (sync, L259-L265) | 装饰器: - | 说明: 构建 GitHub raw 文件地址
- `AutoUpdater._extract_changelog(self, release_data)` (sync, L267-L281) | 装饰器: - | 说明: 从 release body 中提取简易更新日志
- `AutoUpdater._find_asset_download_url(self, release_data, asset_name)` (sync, L283-L288) | 装饰器: - | 说明: 查找指定 release asset 的浏览器下载地址
- `AutoUpdater.check_for_updates(self)` (async, L290-L393) | 装饰器: - | 说明: 检查是否有可用更新
- `AutoUpdater.get_files_to_update(self, manifest)` (async, L395-L438) | 装饰器: - | 说明: 获取需要更新的文件列表（排除已是最新的文件）
- `AutoUpdater.get_files_to_delete(self, manifest)` (async, L440-L454) | 装饰器: - | 说明: 获取本地实际存在且允许删除的旧文件列表
- `AutoUpdater.download_file(self, file_update, session)` (async, L459-L499) | 装饰器: - | 说明: 下载单个文件
- `AutoUpdater._backup_file(self, file_path)` (sync, L501-L523) | 装饰器: - | 说明: 备份文件
- `AutoUpdater._cleanup_empty_parent_dirs(self, directory)` (sync, L525-L535) | 装饰器: - | 说明: 清理因删除文件产生的空目录
- `AutoUpdater.apply_updates(self, files_to_update)` (async, L537-L629) | 装饰器: - | 说明: 应用更新
- `AutoUpdater.apply_deletions(self, files_to_delete)` (async, L631-L684) | 装饰器: - | 说明: 删除 manifest 中声明的旧文件
- `AutoUpdater.perform_update(self, manifest=...)` (async, L686-L767) | 装饰器: - | 说明: 执行完整的更新流程
- `AutoUpdater.get_local_file_hashes(self, file_patterns=...)` (sync, L769-L818) | 装饰器: - | 说明: 获取本地文件的MD5哈希值
- `AutoUpdater.cleanup_old_backups(self, keep_days=...)` (sync, L820-L837) | 装饰器: - | 说明: 清理旧的备份文件
- `AutoUpdater.save_file_hashes(self, version, updated_files=..., deleted_files=...)` (sync, L839-L885) | 装饰器: - | 说明: 保存文件哈希清单到本地
- `AutoUpdater.load_file_hashes(self)` (sync, L887-L905) | 装饰器: - | 说明: 加载本地保存的文件哈希清单
- `AutoUpdater.compare_file_hashes(self)` (sync, L907-L967) | 装饰器: - | 说明: 比较当前文件与保存的哈希清单
- `get_updater()` (sync, L974-L989) | 装饰器: - | 说明: 获取全局更新器实例
- `init_updater(app_dir=..., update_server=..., current_version=...)` (sync, L992-L1019) | 装饰器: - | 说明: 初始化全局更新器

## `config.py`

- 模块说明: 无模块级docstring
- 类数量: 1
- 函数/方法数量: 6

### 类

- `Config` (L5-L86) | 基类: `-` | 方法数: 6 | 说明: 配置管理类

### 函数/方法

- `Config.__new__(cls)` (sync, L15-L19) | 装饰器: - | 说明: -
- `Config._load_config(self)` (sync, L21-L32) | 装饰器: - | 说明: 加载配置文件
- `Config.get(self, key, default=...)` (sync, L34-L53) | 装饰器: - | 说明: 获取配置项
- `Config.set(self, key, value)` (sync, L55-L68) | 装饰器: - | 说明: 设置配置项
- `Config.save(self)` (sync, L70-L77) | 装饰器: - | 说明: 保存配置到文件
- `Config.config(self)` (sync, L80-L86) | 装饰器: `property` | 说明: 获取完整配置

## `cookie_manager.py`

- 模块说明: 无模块级docstring
- 类数量: 1
- 函数/方法数量: 22

### 类

- `CookieManager` (L10-L433) | 基类: `-` | 方法数: 20 | 说明: 管理多账号 Cookie 及其对应的 XianyuLive 任务和关键字

### 函数/方法

- `CookieManager.__init__(self, loop)` (sync, L13-L22) | 装饰器: - | 说明: -
- `CookieManager._load_from_db(self)` (sync, L24-L43) | 装饰器: - | 说明: 从数据库加载所有Cookie、关键字和状态
- `CookieManager.reload_from_db(self)` (sync, L45-L58) | 装饰器: - | 说明: 重新从数据库加载所有数据（用于备份导入后刷新）
- `CookieManager._run_xianyu(self, cookie_id, cookie_value, user_id=...)` (async, L61-L115) | 装饰器: - | 说明: 在事件循环中启动 XianyuLive.main
- `CookieManager._add_cookie_async(self, cookie_id, cookie_value, user_id=...)` (async, L117-L158) | 装饰器: - | 说明: -
- `CookieManager._remove_cookie_async(self, cookie_id)` (async, L160-L186) | 装饰器: - | 说明: -
- `CookieManager.add_cookie(self, cookie_id, cookie_value, kw_list=..., user_id=...)` (sync, L189-L205) | 装饰器: - | 说明: 线程安全新增 Cookie 并启动任务
- `CookieManager.remove_cookie(self, cookie_id)` (sync, L207-L217) | 装饰器: - | 说明: -
- `CookieManager.update_cookie(self, cookie_id, new_value, save_to_db=...)` (sync, L220-L293) | 装饰器: - | 说明: 替换指定账号的 Cookie 并重启任务
- `CookieManager.update_cookie._update()` (async, L228-L282) | 装饰器: - | 说明: -
- `CookieManager.update_keywords(self, cookie_id, kw_list)` (sync, L295-L300) | 装饰器: - | 说明: 线程安全更新关键字
- `CookieManager.list_cookies(self)` (sync, L303-L304) | 装饰器: - | 说明: -
- `CookieManager.get_keywords(self, cookie_id)` (sync, L306-L307) | 装饰器: - | 说明: -
- `CookieManager.update_cookie_status(self, cookie_id, enabled)` (sync, L309-L327) | 装饰器: - | 说明: 更新Cookie的启用/禁用状态
- `CookieManager.get_cookie_status(self, cookie_id)` (sync, L329-L331) | 装饰器: - | 说明: 获取Cookie的启用状态
- `CookieManager.get_enabled_cookies(self)` (sync, L333-L336) | 装饰器: - | 说明: 获取所有启用的Cookie
- `CookieManager.get_xianyu_instance(self, cookie_id)` (sync, L338-L340) | 装饰器: - | 说明: 获取指定Cookie的XianyuLive实例（如果正在运行）
- `CookieManager._start_cookie_task(self, cookie_id)` (sync, L342-L373) | 装饰器: - | 说明: 启动指定Cookie的任务
- `CookieManager._stop_cookie_task(self, cookie_id)` (sync, L375-L414) | 装饰器: - | 说明: 停止指定Cookie的任务
- `CookieManager._stop_cookie_task._stop_task_async()` (async, L381-L399) | 装饰器: - | 说明: 异步停止任务并等待清理
- `CookieManager.update_auto_confirm_setting(self, cookie_id, auto_confirm)` (sync, L416-L429) | 装饰器: - | 说明: 实时更新账号的自动确认发货设置
- `CookieManager.get_auto_confirm_setting(self, cookie_id)` (sync, L431-L433) | 装饰器: - | 说明: 获取账号的自动确认发货设置

## `db_manager.py`

- 模块说明: 无模块级docstring
- 类数量: 1
- 函数/方法数量: 204

### 类

- `DBManager` (L18-L8226) | 基类: `-` | 方法数: 203 | 说明: SQLite数据库管理，持久化存储Cookie和关键字

### 函数/方法

- `DBManager.__init__(self, db_path=...)` (sync, L21-L79) | 装饰器: - | 说明: 初始化数据库连接和表结构
- `DBManager._init_secret_cipher(self)` (sync, L81-L101) | 装饰器: - | 说明: 初始化敏感字段加密器。
- `DBManager._is_encrypted_secret(self, value)` (sync, L103-L104) | 装饰器: - | 说明: -
- `DBManager._encrypt_secret(self, value)` (sync, L106-L115) | 装饰器: - | 说明: -
- `DBManager._decrypt_secret(self, value)` (sync, L117-L127) | 装饰器: - | 说明: -
- `DBManager._migrate_plaintext_cookie_secrets(self)` (sync, L129-L162) | 装饰器: - | 说明: 将 cookies 表中的明文敏感字段迁移为密文存储。
- `DBManager._normalize_order_status(self, status)` (sync, L164-L213) | 装饰器: - | 说明: 标准化订单状态，统一为系统内部状态值。
- `DBManager._get_order_status_priority(self, status)` (sync, L215-L229) | 装饰器: - | 说明: -
- `DBManager.resolve_external_order_status(self, current_status, incoming_status, source=...)` (sync, L231-L273) | 装饰器: - | 说明: 合并外部/旁路状态写入，避免更粗粒度状态覆盖内部进度状态。
- `DBManager.init_db(self)` (sync, L275-L904) | 装饰器: - | 说明: 初始化数据库表结构
- `DBManager._migrate_database(self, cursor)` (sync, L906-L964) | 装饰器: - | 说明: 执行数据库迁移
- `DBManager._update_cards_table_constraints(self, cursor)` (sync, L966-L1035) | 装饰器: - | 说明: 更新cards表的CHECK约束以支持image和yifan_api类型
- `DBManager._migrate_notification_templates(self, cursor)` (sync, L1037-L1106) | 装饰器: - | 说明: 迁移notification_templates表以支持新的模板类型
- `DBManager.check_and_upgrade_db(self, cursor)` (sync, L1108-L1176) | 装饰器: - | 说明: 检查数据库版本并执行必要的升级
- `DBManager.update_admin_user_id(self, cursor)` (sync, L1178-L1326) | 装饰器: - | 说明: 更新admin用户ID
- `DBManager.upgrade_notification_channels_table(self, cursor)` (sync, L1328-L1418) | 装饰器: - | 说明: 升级notification_channels表的type字段约束
- `DBManager.upgrade_notification_channels_types(self, cursor)` (sync, L1420-L1517) | 装饰器: - | 说明: 升级notification_channels表支持更多渠道类型
- `DBManager.upgrade_cookies_table_for_account_login(self, cursor)` (sync, L1519-L1558) | 装饰器: - | 说明: 升级cookies表支持账号密码登录功能
- `DBManager.upgrade_cookies_table_for_proxy(self, cursor)` (sync, L1560-L1614) | 装饰器: - | 说明: 升级cookies表支持代理配置功能
- `DBManager.upgrade_users_table_for_admin(self, cursor)` (sync, L1616-L1639) | 装饰器: - | 说明: 升级users表支持管理员权限字段
- `DBManager.migrate_legacy_data(self, cursor)` (sync, L1641-L1664) | 装饰器: - | 说明: 迁移遗留数据到新表结构
- `DBManager._migrate_table_data(self, cursor, table_name)` (sync, L1666-L1699) | 装饰器: - | 说明: 迁移指定表的数据
- `DBManager._normalize_channel_type(self, old_type)` (sync, L1701-L1716) | 装饰器: - | 说明: 标准化通知渠道类型
- `DBManager._migrate_keywords_table_constraints(self, cursor)` (sync, L1718-L1776) | 装饰器: - | 说明: 迁移keywords表的约束，支持基于商品ID的唯一性校验
- `DBManager.close(self)` (sync, L1778-L1782) | 装饰器: - | 说明: 关闭数据库连接
- `DBManager.get_connection(self)` (sync, L1784-L1788) | 装饰器: - | 说明: 获取数据库连接，如果已关闭则重新连接
- `DBManager._log_sql(self, sql, params=..., operation=...)` (sync, L1790-L1833) | 装饰器: - | 说明: 记录SQL执行日志
- `DBManager._execute_sql(self, cursor, sql, params=...)` (sync, L1835-L1841) | 装饰器: - | 说明: 执行SQL并记录日志
- `DBManager._executemany_sql(self, cursor, sql, params_list)` (sync, L1843-L1846) | 装饰器: - | 说明: 批量执行SQL并记录日志
- `DBManager.execute_query(self, sql, params=...)` (sync, L1848-L1860) | 装饰器: - | 说明: 执行查询并返回结果
- `DBManager.save_cookie(self, cookie_id, cookie_value, user_id=...)` (sync, L1863-L1900) | 装饰器: - | 说明: 保存Cookie到数据库，如存在则更新
- `DBManager.delete_cookie(self, cookie_id)` (sync, L1903-L1918) | 装饰器: - | 说明: 从数据库删除Cookie及其关键字
- `DBManager.get_cookie(self, cookie_id)` (sync, L1920-L1930) | 装饰器: - | 说明: 获取指定Cookie值
- `DBManager.get_all_cookies(self, user_id=...)` (sync, L1932-L1944) | 装饰器: - | 说明: 获取所有Cookie（支持用户隔离）
- `DBManager.get_cookie_by_id(self, cookie_id)` (sync, L1948-L1973) | 装饰器: - | 说明: 根据ID获取Cookie信息
- `DBManager.get_cookie_details(self, cookie_id)` (sync, L1975-L2012) | 装饰器: - | 说明: 获取Cookie的详细信息，包括user_id、auto_confirm、remark、pause_duration、username、password、show_browser和代理配置
- `DBManager.update_auto_confirm(self, cookie_id, auto_confirm)` (sync, L2014-L2025) | 装饰器: - | 说明: 更新Cookie的自动确认发货设置
- `DBManager.update_cookie_remark(self, cookie_id, remark)` (sync, L2027-L2038) | 装饰器: - | 说明: 更新Cookie的备注
- `DBManager.update_cookie_pause_duration(self, cookie_id, pause_duration)` (sync, L2040-L2051) | 装饰器: - | 说明: 更新Cookie的自动回复暂停时间
- `DBManager.get_cookie_pause_duration(self, cookie_id)` (sync, L2053-L2073) | 装饰器: - | 说明: 获取Cookie的自动回复暂停时间
- `DBManager.update_cookie_account_info(self, cookie_id, cookie_value=..., username=..., password=..., show_browser=..., user_id=...)` (sync, L2075-L2163) | 装饰器: - | 说明: 更新Cookie的账号信息（包括cookie值、用户名、密码和显示浏览器设置）
- `DBManager.update_cookie_proxy_config(self, cookie_id, proxy_type=..., proxy_host=..., proxy_port=..., proxy_user=..., proxy_pass=...)` (sync, L2165-L2227) | 装饰器: - | 说明: 更新Cookie的代理配置
- `DBManager.get_cookie_proxy_config(self, cookie_id)` (sync, L2229-L2267) | 装饰器: - | 说明: 获取Cookie的代理配置
- `DBManager.get_auto_confirm(self, cookie_id)` (sync, L2269-L2281) | 装饰器: - | 说明: 获取Cookie的自动确认发货设置
- `DBManager.get_auto_comment(self, cookie_id)` (sync, L2284-L2296) | 装饰器: - | 说明: 获取Cookie的自动好评设置
- `DBManager.update_auto_comment(self, cookie_id, auto_comment)` (sync, L2298-L2309) | 装饰器: - | 说明: 更新Cookie的自动好评设置
- `DBManager.get_comment_templates(self, cookie_id)` (sync, L2311-L2337) | 装饰器: - | 说明: 获取账号的好评模板列表
- `DBManager.get_active_comment_template(self, cookie_id)` (sync, L2339-L2364) | 装饰器: - | 说明: 获取账号当前激活的好评模板
- `DBManager.add_comment_template(self, cookie_id, name, content, is_active=...)` (sync, L2366-L2393) | 装饰器: - | 说明: 添加好评模板
- `DBManager.update_comment_template(self, template_id, name=..., content=..., is_active=...)` (sync, L2395-L2443) | 装饰器: - | 说明: 更新好评模板
- `DBManager.delete_comment_template(self, template_id)` (sync, L2445-L2457) | 装饰器: - | 说明: 删除好评模板
- `DBManager.set_active_comment_template(self, cookie_id, template_id)` (sync, L2459-L2474) | 装饰器: - | 说明: 设置激活的好评模板
- `DBManager.save_keywords(self, cookie_id, keywords)` (sync, L2477-L2481) | 装饰器: - | 说明: 保存关键字列表，先删除旧数据再插入新数据（向后兼容方法）
- `DBManager.save_keywords_with_item_id(self, cookie_id, keywords)` (sync, L2483-L2513) | 装饰器: - | 说明: 保存关键字列表（包含商品ID），先删除旧数据再插入新数据
- `DBManager.save_text_keywords_only(self, cookie_id, keywords)` (sync, L2515-L2567) | 装饰器: - | 说明: 保存文本关键字列表，只删除文本类型的关键词，保留图片关键词
- `DBManager.get_keywords(self, cookie_id)` (sync, L2569-L2578) | 装饰器: - | 说明: 获取指定Cookie的关键字列表（向后兼容方法）
- `DBManager.get_keywords_with_item_id(self, cookie_id)` (sync, L2580-L2589) | 装饰器: - | 说明: 获取指定Cookie的关键字列表（包含商品ID）
- `DBManager.check_keyword_duplicate(self, cookie_id, keyword, item_id=...)` (sync, L2591-L2611) | 装饰器: - | 说明: 检查关键词是否重复
- `DBManager.save_image_keyword(self, cookie_id, keyword, image_url, item_id=...)` (sync, L2613-L2633) | 装饰器: - | 说明: 保存图片关键词（调用前应先检查重复）
- `DBManager.get_keywords_with_type(self, cookie_id)` (sync, L2635-L2663) | 装饰器: - | 说明: 获取指定Cookie的关键字列表（包含类型信息和商品名称）
- `DBManager.update_keyword_image_url(self, cookie_id, keyword, new_image_url)` (sync, L2665-L2689) | 装饰器: - | 说明: 更新关键词的图片URL
- `DBManager.delete_keyword_by_index(self, cookie_id, index)` (sync, L2691-L2716) | 装饰器: - | 说明: 根据索引删除关键词
- `DBManager.get_all_keywords(self, user_id=...)` (sync, L2719-L2744) | 装饰器: - | 说明: 获取所有Cookie的关键字（支持用户隔离）
- `DBManager.save_cookie_status(self, cookie_id, enabled)` (sync, L2746-L2759) | 装饰器: - | 说明: 保存Cookie的启用状态
- `DBManager.get_cookie_status(self, cookie_id)` (sync, L2761-L2771) | 装饰器: - | 说明: 获取Cookie的启用状态
- `DBManager.get_all_cookie_status(self)` (sync, L2773-L2788) | 装饰器: - | 说明: 获取所有Cookie的启用状态
- `DBManager.save_ai_reply_settings(self, cookie_id, settings)` (sync, L2791-L2820) | 装饰器: - | 说明: 保存AI回复设置
- `DBManager.get_ai_reply_settings(self, cookie_id)` (sync, L2822-L2872) | 装饰器: - | 说明: 获取AI回复设置
- `DBManager.get_all_ai_reply_settings(self)` (sync, L2874-L2904) | 装饰器: - | 说明: 获取所有账号的AI回复设置
- `DBManager.save_ai_config_preset(self, user_id, preset_name, model_name, api_key=..., base_url=..., api_type=...)` (sync, L2907-L2928) | 装饰器: - | 说明: 保存AI配置预设（存在则更新）
- `DBManager.get_ai_config_presets(self, user_id)` (sync, L2930-L2956) | 装饰器: - | 说明: 获取用户的所有AI配置预设
- `DBManager.delete_ai_config_preset(self, user_id, preset_id)` (sync, L2958-L2973) | 装饰器: - | 说明: 删除AI配置预设（带user_id校验）
- `DBManager.save_default_reply(self, cookie_id, enabled, reply_content=..., reply_once=...)` (sync, L2976-L2989) | 装饰器: - | 说明: 保存默认回复设置
- `DBManager.get_default_reply(self, cookie_id)` (sync, L2991-L3010) | 装饰器: - | 说明: 获取指定账号的默认回复设置
- `DBManager.get_all_default_replies(self)` (sync, L3012-L3031) | 装饰器: - | 说明: 获取所有账号的默认回复设置
- `DBManager.add_default_reply_record(self, cookie_id, chat_id)` (sync, L3033-L3045) | 装饰器: - | 说明: 记录已回复的chat_id
- `DBManager.has_default_reply_record(self, cookie_id, chat_id)` (sync, L3047-L3059) | 装饰器: - | 说明: 检查是否已经回复过该chat_id
- `DBManager.clear_default_reply_records(self, cookie_id)` (sync, L3061-L3070) | 装饰器: - | 说明: 清空指定账号的默认回复记录
- `DBManager.delete_default_reply(self, cookie_id)` (sync, L3072-L3084) | 装饰器: - | 说明: 删除指定账号的默认回复设置
- `DBManager.create_notification_channel(self, name, channel_type, config, user_id=...)` (sync, L3087-L3103) | 装饰器: - | 说明: 创建通知渠道
- `DBManager.get_notification_channels(self, user_id=...)` (sync, L3105-L3139) | 装饰器: - | 说明: 获取所有通知渠道
- `DBManager.get_notification_channel(self, channel_id, user_id=...)` (sync, L3141-L3172) | 装饰器: - | 说明: 获取指定通知渠道
- `DBManager.update_notification_channel(self, channel_id, name, config, enabled=..., user_id=...)` (sync, L3174-L3197) | 装饰器: - | 说明: 更新通知渠道
- `DBManager.delete_notification_channel(self, channel_id, user_id=...)` (sync, L3199-L3214) | 装饰器: - | 说明: 删除通知渠道
- `DBManager.set_message_notification(self, cookie_id, channel_id, enabled=...)` (sync, L3217-L3232) | 装饰器: - | 说明: 设置账号的消息通知
- `DBManager.get_account_notifications(self, cookie_id)` (sync, L3234-L3262) | 装饰器: - | 说明: 获取账号的通知配置
- `DBManager.get_all_message_notifications(self)` (sync, L3264-L3296) | 装饰器: - | 说明: 获取所有账号的通知配置
- `DBManager.delete_message_notification(self, notification_id, user_id=...)` (sync, L3298-L3318) | 装饰器: - | 说明: 删除消息通知配置
- `DBManager.delete_account_notifications(self, cookie_id, user_id=...)` (sync, L3320-L3340) | 装饰器: - | 说明: 删除账号的所有消息通知配置
- `DBManager.get_all_notification_templates(self)` (sync, L3343-L3367) | 装饰器: - | 说明: 获取所有通知模板
- `DBManager.get_notification_template(self, template_type)` (sync, L3369-L3392) | 装饰器: - | 说明: 获取指定类型的通知模板
- `DBManager.update_notification_template(self, template_type, template)` (sync, L3394-L3410) | 装饰器: - | 说明: 更新通知模板
- `DBManager.reset_notification_template(self, template_type)` (sync, L3412-L3473) | 装饰器: - | 说明: 重置通知模板为默认值
- `DBManager.get_default_notification_template(self, template_type)` (sync, L3475-L3532) | 装饰器: - | 说明: 获取默认通知模板
- `DBManager.export_backup(self, user_id=...)` (sync, L3535-L3609) | 装饰器: - | 说明: 导出系统备份数据（支持用户隔离）
- `DBManager.import_backup(self, backup_data, user_id=...)` (sync, L3611-L3699) | 装饰器: - | 说明: 导入系统备份数据（支持用户隔离）
- `DBManager.get_system_setting(self, key)` (sync, L3702-L3712) | 装饰器: - | 说明: 获取系统设置
- `DBManager.set_system_setting(self, key, value, description=...)` (sync, L3714-L3729) | 装饰器: - | 说明: 设置系统设置
- `DBManager.get_all_system_settings(self)` (sync, L3731-L3745) | 装饰器: - | 说明: 获取所有系统设置
- `DBManager.create_user(self, username, email, password)` (sync, L3751-L3773) | 装饰器: - | 说明: 创建新用户
- `DBManager.get_user_by_username(self, username)` (sync, L3775-L3815) | 装饰器: - | 说明: 根据用户名获取用户信息
- `DBManager.get_user_by_email(self, email)` (sync, L3817-L3857) | 装饰器: - | 说明: 根据邮箱获取用户信息
- `DBManager.verify_user_password(self, username, password)` (sync, L3859-L3866) | 装饰器: - | 说明: 验证用户密码
- `DBManager.update_user_password(self, username, new_password)` (sync, L3868-L3891) | 装饰器: - | 说明: 更新用户密码
- `DBManager.generate_verification_code(self)` (sync, L3893-L3895) | 装饰器: - | 说明: 生成6位数字验证码
- `DBManager.generate_captcha(self)` (sync, L3897-L3961) | 装饰器: - | 说明: 生成图形验证码
- `DBManager.save_captcha(self, session_id, captcha_text, expires_minutes=...)` (sync, L3963-L3984) | 装饰器: - | 说明: 保存图形验证码
- `DBManager.verify_captcha(self, session_id, user_input)` (sync, L3986-L4012) | 装饰器: - | 说明: 验证图形验证码
- `DBManager.save_verification_code(self, email, code, code_type=..., expires_minutes=...)` (sync, L4014-L4032) | 装饰器: - | 说明: 保存邮箱验证码
- `DBManager.verify_email_code(self, email, code, code_type=...)` (sync, L4034-L4062) | 装饰器: - | 说明: 验证邮箱验证码
- `DBManager.send_verification_email(self, email, code)` (async, L4064-L4117) | 装饰器: - | 说明: 发送验证码邮件（支持SMTP和API两种方式）
- `DBManager._send_email_via_smtp(self, email, subject, text_content, smtp_server, smtp_port, smtp_user, smtp_password, smtp_from, smtp_use_tls, smtp_use_ssl)` (async, L4119-L4155) | 装饰器: - | 说明: 使用SMTP方式发送邮件
- `DBManager._send_email_via_api(self, email, subject, text_content)` (async, L4157-L4188) | 装饰器: - | 说明: 使用API方式发送邮件
- `DBManager.create_card(self, name, card_type, api_config=..., text_content=..., data_content=..., image_url=..., description=..., enabled=..., delay_seconds=..., is_multi_spec=..., spec_name=..., spec_value=..., spec_name_2=..., spec_value_2=..., user_id=...)` (sync, L4192-L4259) | 装饰器: - | 说明: 创建新卡券（支持双规格）
- `DBManager.get_all_cards(self, user_id=...)` (sync, L4261-L4319) | 装饰器: - | 说明: 获取所有卡券（支持用户隔离）
- `DBManager.get_card_by_id(self, card_id, user_id=...)` (sync, L4321-L4375) | 装饰器: - | 说明: 根据ID获取卡券（支持用户隔离）
- `DBManager.update_card(self, card_id, name=..., card_type=..., api_config=..., text_content=..., data_content=..., image_url=..., description=..., enabled=..., delay_seconds=..., is_multi_spec=..., spec_name=..., spec_value=..., spec_name_2=..., spec_value_2=..., user_id=...)` (sync, L4377-L4477) | 装饰器: - | 说明: 更新卡券（支持用户隔离）
- `DBManager.update_card_image_url(self, card_id, new_image_url)` (sync, L4479-L4503) | 装饰器: - | 说明: 更新卡券的图片URL
- `DBManager.create_delivery_rule(self, keyword, card_id, delivery_count=..., enabled=..., description=..., user_id=...)` (sync, L4507-L4531) | 装饰器: - | 说明: 创建发货规则
- `DBManager.get_all_delivery_rules(self, user_id=...)` (sync, L4533-L4586) | 装饰器: - | 说明: 获取所有发货规则
- `DBManager.get_delivery_rules_by_keyword(self, keyword, user_id=..., only_non_multi_spec=...)` (sync, L4588-L4681) | 装饰器: - | 说明: 根据关键字获取匹配的发货规则
- `DBManager.get_delivery_rule_by_id(self, rule_id, user_id=...)` (sync, L4683-L4734) | 装饰器: - | 说明: 根据ID获取发货规则（支持用户隔离）
- `DBManager.update_delivery_rule(self, rule_id, keyword=..., card_id=..., delivery_count=..., enabled=..., description=..., user_id=...)` (sync, L4736-L4795) | 装饰器: - | 说明: 更新发货规则（支持用户隔离）
- `DBManager.increment_delivery_times(self, rule_id)` (sync, L4797-L4832) | 装饰器: - | 说明: 增加发货次数（同时更新今日发货次数）
- `DBManager.get_today_delivery_count(self, user_id=...)` (sync, L4834-L4858) | 装饰器: - | 说明: 获取今日发货总数
- `DBManager.create_delivery_log(self, user_id=..., cookie_id=..., order_id=..., item_id=..., buyer_id=..., buyer_nick=..., rule_id=..., rule_keyword=..., card_type=..., match_mode=..., channel=..., status=..., reason=...)` (sync, L4860-L4894) | 装饰器: - | 说明: 记录一次真实发货尝试日志（成功/失败）。
- `DBManager.upsert_delivery_finalization_state(self, order_id, unit_index=..., cookie_id=..., item_id=..., buyer_id=..., channel=..., status=..., delivery_meta=..., last_error=...)` (sync, L4896-L4929) | 装饰器: - | 说明: 记录发货消息已发送但仍需 finalize 的状态。
- `DBManager.get_delivery_finalization_state(self, order_id, unit_index=...)` (sync, L4931-L4963) | 装饰器: - | 说明: 获取订单某个发货单元的 finalize 状态。
- `DBManager.get_delivery_finalization_states(self, order_id)` (sync, L4965-L4998) | 装饰器: - | 说明: 获取订单全部发货单元的 finalize 状态。
- `DBManager.get_delivery_progress_summary(self, order_id, expected_quantity=...)` (sync, L5000-L5050) | 装饰器: - | 说明: 汇总订单的多数量发货进度。
- `DBManager.get_recent_delivery_logs(self, user_id, limit=...)` (sync, L5052-L5089) | 装饰器: - | 说明: 获取最近发货日志（按用户隔离）。
- `DBManager.get_delivery_rules_by_keyword_and_spec(self, keyword, spec_name=..., spec_value=..., spec_name_2=..., spec_value_2=..., user_id=..., expected_mode=...)` (sync, L5091-L5249) | 装饰器: - | 说明: 根据关键字和规格信息获取匹配的发货规则（支持双规格）
- `DBManager.get_delivery_rules_by_keyword_and_spec._normalize_spec_for_match(value)` (sync, L5112-L5116) | 装饰器: - | 说明: 规格匹配标准化：忽略大小写、前后空白、半角/全角空格差异。
- `DBManager.delete_card(self, card_id, user_id=...)` (sync, L5251-L5271) | 装饰器: - | 说明: 删除卡券（支持用户隔离）
- `DBManager.delete_delivery_rule(self, rule_id, user_id=...)` (sync, L5273-L5293) | 装饰器: - | 说明: 删除发货规则（支持用户隔离）
- `DBManager.reserve_batch_data(self, card_id, order_id, unit_index=..., cookie_id=..., buyer_id=..., ttl_minutes=...)` (sync, L5295-L5372) | 装饰器: - | 说明: 原子预占一条批量数据，避免并发订单读取到同一条卡密。
- `DBManager.mark_batch_data_reservation_sent(self, reservation_id)` (sync, L5374-L5401) | 装饰器: - | 说明: 标记预占卡密已发送成功。
- `DBManager.finalize_batch_data_reservation(self, reservation_id)` (sync, L5403-L5430) | 装饰器: - | 说明: 完成批量数据预占，进入 consumed 状态。
- `DBManager.release_batch_data_reservation(self, reservation_id, error=..., expired=...)` (sync, L5432-L5476) | 装饰器: - | 说明: 释放未发送成功的预占卡密并回滚到卡池头部。
- `DBManager.recover_stale_batch_data_reservations(self, ttl_minutes=...)` (sync, L5478-L5501) | 装饰器: - | 说明: 恢复超时未发送的批量数据预占。
- `DBManager.peek_batch_data(self, card_id, line_index=...)` (sync, L5503-L5529) | 装饰器: - | 说明: 预览批量数据指定位置的记录，不执行消费。
- `DBManager.consume_specific_batch_data(self, card_id, expected_line)` (sync, L5531-L5577) | 装饰器: - | 说明: 仅当第一条记录与预期一致时消费批量数据，避免误删其他卡密。
- `DBManager.consume_batch_data(self, card_id)` (sync, L5579-L5621) | 装饰器: - | 说明: 消费批量数据的第一条记录（线程安全）
- `DBManager.save_item_basic_info(self, cookie_id, item_id, item_title=..., item_description=..., item_category=..., item_price=..., item_detail=...)` (sync, L5625-L5705) | 装饰器: - | 说明: 保存或更新商品基本信息，使用原子操作避免并发问题
- `DBManager.save_item_info(self, cookie_id, item_id, item_data=...)` (sync, L5707-L5807) | 装饰器: - | 说明: 保存或更新商品信息
- `DBManager.get_item_info(self, cookie_id, item_id)` (sync, L5809-L5844) | 装饰器: - | 说明: 获取商品信息
- `DBManager.update_item_multi_spec_status(self, cookie_id, item_id, is_multi_spec)` (sync, L5846-L5868) | 装饰器: - | 说明: 更新商品的多规格状态
- `DBManager.get_item_multi_spec_status(self, cookie_id, item_id)` (sync, L5870-L5887) | 装饰器: - | 说明: 获取商品的多规格状态
- `DBManager.update_item_multi_quantity_delivery_status(self, cookie_id, item_id, multi_quantity_delivery)` (sync, L5889-L5911) | 装饰器: - | 说明: 更新商品的多数量发货状态
- `DBManager.get_item_multi_quantity_delivery_status(self, cookie_id, item_id)` (sync, L5913-L5930) | 装饰器: - | 说明: 获取商品的多数量发货状态
- `DBManager.get_items_by_cookie(self, cookie_id)` (sync, L5932-L5969) | 装饰器: - | 说明: 获取指定Cookie的所有商品信息
- `DBManager.get_all_items(self)` (sync, L5971-L6004) | 装饰器: - | 说明: 获取所有商品信息
- `DBManager.update_item_detail(self, cookie_id, item_id, item_detail)` (sync, L6006-L6038) | 装饰器: - | 说明: 更新商品详情（不覆盖商品标题等基本信息）
- `DBManager.update_item_title_only(self, cookie_id, item_id, item_title)` (sync, L6040-L6079) | 装饰器: - | 说明: 仅更新商品标题（并发安全）
- `DBManager.batch_save_item_basic_info(self, items_data)` (sync, L6081-L6164) | 装饰器: - | 说明: 批量保存商品基本信息（并发安全）
- `DBManager.batch_update_item_title_price(self, items_data)` (sync, L6166-L6231) | 装饰器: - | 说明: 批量更新商品标题和价格（不更新商品详情）
- `DBManager.delete_item_info(self, cookie_id, item_id)` (sync, L6233-L6260) | 装饰器: - | 说明: 删除商品信息
- `DBManager.batch_delete_item_info(self, items_to_delete)` (sync, L6262-L6309) | 装饰器: - | 说明: 批量删除商品信息
- `DBManager.get_user_settings(self, user_id)` (sync, L6313-L6336) | 装饰器: - | 说明: 获取用户的所有设置
- `DBManager.get_user_setting(self, user_id, key)` (sync, L6338-L6360) | 装饰器: - | 说明: 获取用户的特定设置
- `DBManager.set_user_setting(self, user_id, key, value, description=...)` (sync, L6362-L6378) | 装饰器: - | 说明: 设置用户配置
- `DBManager.get_all_users(self)` (sync, L6382-L6424) | 装饰器: - | 说明: 获取所有用户信息（管理员专用）
- `DBManager.get_user_by_id(self, user_id)` (sync, L6426-L6466) | 装饰器: - | 说明: 根据ID获取用户信息
- `DBManager.update_user_admin_status(self, user_id, is_admin)` (sync, L6468-L6484) | 装饰器: - | 说明: 更新用户管理员状态
- `DBManager.delete_user_and_data(self, user_id)` (sync, L6486-L6536) | 装饰器: - | 说明: 删除用户及其所有相关数据
- `DBManager.get_table_data(self, table_name)` (sync, L6538-L6565) | 装饰器: - | 说明: 获取指定表的所有数据
- `DBManager._is_valid_buyer_id(buyer_id)` (sync, L6571-L6575) | 装饰器: `staticmethod` | 说明: 检查 buyer_id 是否为有效值（非占位符）
- `DBManager.insert_or_update_order(self, order_id, item_id=..., buyer_id=..., spec_name=..., spec_value=..., quantity=..., amount=..., order_status=..., cookie_id=..., sid=..., spec_name_2=..., spec_value_2=..., buyer_nick=..., pre_refund_status=..., clear_pre_refund_status=..., bargain_flow_detected=..., bargain_success_detected=...)` (sync, L6577-L6718) | 装饰器: - | 说明: 插入或更新订单信息
- `DBManager.get_order_by_id(self, order_id)` (sync, L6720-L6757) | 装饰器: - | 说明: 根据订单ID获取订单信息
- `DBManager.get_order_pre_refund_status(self, order_id)` (sync, L6759-L6771) | 装饰器: - | 说明: 获取订单退款前状态，用于退款撤销时跨重启回退。
- `DBManager.get_orders_by_cookie(self, cookie_id, limit=...)` (sync, L6773-L6808) | 装饰器: - | 说明: 根据Cookie ID获取订单列表
- `DBManager.delete_order(self, order_id, cookie_id=...)` (sync, L6810-L6830) | 装饰器: - | 说明: 删除订单，可选限定所属账号。
- `DBManager.update_buyer_nick_by_buyer_id(self, buyer_id, buyer_nick, cookie_id=...)` (sync, L6832-L6876) | 装饰器: - | 说明: 根据买家ID更新所有相关订单的买家昵称
- `DBManager.get_recent_order_by_buyer_id(self, buyer_id, cookie_id=..., status=..., minutes=...)` (sync, L6878-L6953) | 装饰器: - | 说明: 根据买家ID获取最近的订单信息
- `DBManager.get_recent_order_by_sid(self, sid, cookie_id=..., status=..., minutes=...)` (sync, L6955-L7049) | 装饰器: - | 说明: 根据会话ID(sid)获取最近的订单信息
- `DBManager.find_recent_orders_by_match_context(self, sid=..., buyer_id=..., item_id=..., cookie_id=..., statuses=..., exclude_order_id=..., minutes=..., limit=...)` (sync, L7051-L7160) | 装饰器: - | 说明: 根据会话/买家/商品匹配键获取最近订单列表。
- `DBManager.update_order_yifan_status(self, order_id, yifan_orderno=..., delivery_status=..., callback_data=...)` (sync, L7162-L7241) | 装饰器: - | 说明: 更新订单的亦凡API状态
- `DBManager.get_order_info(self, order_id)` (sync, L7243-L7320) | 装饰器: - | 说明: 获取订单完整信息（包括亦凡回调相关信息）
- `DBManager.get_order_by_yifan_orderno(self, yifan_orderno)` (sync, L7322-L7374) | 装饰器: - | 说明: 根据亦凡订单号查找订单信息
- `DBManager.update_order_chat_id(self, order_id, chat_id)` (sync, L7376-L7405) | 装饰器: - | 说明: 更新订单的chat_id（用于后续回调通知）
- `DBManager.delete_table_record(self, table_name, record_id)` (sync, L7407-L7453) | 装饰器: - | 说明: 删除指定表的指定记录
- `DBManager.clear_table_data(self, table_name)` (sync, L7455-L7474) | 装饰器: - | 说明: 清空指定表的所有数据
- `DBManager.upgrade_keywords_table_for_image_support(self, cursor)` (sync, L7476-L7501) | 装饰器: - | 说明: 升级keywords表以支持图片关键词
- `DBManager.get_item_replay(self, item_id)` (sync, L7502-L7529) | 装饰器: - | 说明: 根据商品ID获取商品回复信息，并返回统一格式
- `DBManager.get_item_reply(self, cookie_id, item_id)` (sync, L7531-L7561) | 装饰器: - | 说明: 获取指定账号和商品的回复内容
- `DBManager.update_item_reply(self, cookie_id, item_id, reply_content)` (sync, L7563-L7595) | 装饰器: - | 说明: 更新指定cookie和item的回复内容及更新时间
- `DBManager.get_itemReplays_by_cookie(self, cookie_id)` (sync, L7597-L7629) | 装饰器: - | 说明: 获取指定Cookie的所有商品信息
- `DBManager.delete_item_reply(self, cookie_id, item_id)` (sync, L7631-L7654) | 装饰器: - | 说明: 删除指定 cookie_id 和 item_id 的商品回复
- `DBManager.batch_delete_item_replies(self, items)` (sync, L7656-L7692) | 装饰器: - | 说明: 批量删除商品回复
- `DBManager.add_risk_control_log(self, cookie_id, event_type=..., event_description=..., processing_result=..., processing_status=..., error_message=...)` (sync, L7696-L7725) | 装饰器: - | 说明: 添加风控日志记录
- `DBManager.update_risk_control_log(self, log_id, processing_result=..., processing_status=..., error_message=...)` (sync, L7727-L7773) | 装饰器: - | 说明: 更新风控日志记录
- `DBManager.get_risk_control_logs(self, cookie_id=..., processing_status=..., limit=..., offset=...)` (sync, L7775-L7826) | 装饰器: - | 说明: 获取风控日志列表
- `DBManager.get_risk_control_logs_count(self, cookie_id=..., processing_status=...)` (sync, L7828-L7863) | 装饰器: - | 说明: 获取风控日志总数
- `DBManager.delete_risk_control_log(self, log_id)` (sync, L7865-L7883) | 装饰器: - | 说明: 删除风控日志记录
- `DBManager.cleanup_old_data(self, days=...)` (sync, L7885-L7981) | 装饰器: - | 说明: 清理过期的历史数据，防止数据库无限增长
- `DBManager.calculate_next_daily_run(self, run_hour, random_delay_max=..., include_today=...)` (sync, L7985-L7999) | 装饰器: - | 说明: 计算每日定时任务的下次运行时间
- `DBManager.create_scheduled_task(self, name, task_type, account_id, user_id=..., interval_hours=..., delay_minutes=..., random_delay_max=..., next_run_at=..., enabled=...)` (sync, L8001-L8032) | 装饰器: - | 说明: 创建定时任务
- `DBManager.get_scheduled_tasks(self, user_id=...)` (sync, L8034-L8068) | 装饰器: - | 说明: 获取定时任务列表
- `DBManager.get_scheduled_task(self, task_id)` (sync, L8070-L8094) | 装饰器: - | 说明: 获取单个定时任务
- `DBManager.get_scheduled_task_by_account(self, account_id, user_id=..., task_type=...)` (sync, L8096-L8133) | 装饰器: - | 说明: 按账号获取最新的定时任务
- `DBManager.update_scheduled_task(self, task_id, **kwargs)` (sync, L8135-L8162) | 装饰器: - | 说明: 更新定时任务
- `DBManager.delete_scheduled_task(self, task_id)` (sync, L8164-L8175) | 装饰器: - | 说明: 删除定时任务
- `DBManager.get_due_tasks(self)` (sync, L8177-L8206) | 装饰器: - | 说明: 获取到期需要执行的任务
- `DBManager.update_task_run_result(self, task_id, result, next_run_at)` (sync, L8208-L8226) | 装饰器: - | 说明: 更新任务执行结果和下次运行时间

## `file_log_collector.py`

- 模块说明: 基于文件监控的日志收集器
- 类数量: 1
- 函数/方法数量: 10

### 类

- `FileLogCollector` (L15-L207) | 基类: `-` | 方法数: 8 | 说明: 基于文件监控的日志收集器

### 函数/方法

- `FileLogCollector.__init__(self, max_logs=...)` (sync, L18-L28) | 装饰器: - | 说明: -
- `FileLogCollector.setup_file_monitoring(self)` (sync, L30-L55) | 装饰器: - | 说明: 设置文件监控
- `FileLogCollector.setup_loguru_file_output(self)` (sync, L57-L93) | 装饰器: - | 说明: 设置loguru输出到文件
- `FileLogCollector.monitor_file(self)` (sync, L95-L117) | 装饰器: - | 说明: 监控日志文件变化
- `FileLogCollector.parse_log_line(self, line)` (sync, L119-L163) | 装饰器: - | 说明: 解析日志行
- `FileLogCollector.get_logs(self, lines=..., level_filter=..., source_filter=...)` (sync, L165-L178) | 装饰器: - | 说明: 获取日志记录
- `FileLogCollector.clear_logs(self)` (sync, L180-L183) | 装饰器: - | 说明: 清空日志
- `FileLogCollector.get_stats(self)` (sync, L185-L207) | 装饰器: - | 说明: 获取日志统计信息
- `get_file_log_collector()` (sync, L215-L224) | 装饰器: - | 说明: 获取全局文件日志收集器实例
- `setup_file_logging()` (sync, L227-L230) | 装饰器: - | 说明: 设置文件日志系统

## `generate_update_manifest.py`

- 模块说明: 更新清单生成工具
- 类数量: 0
- 函数/方法数量: 19

### 函数/方法

- `calculate_md5(file_path)` (sync, L79-L88) | 装饰器: - | 说明: 计算文件MD5
- `get_file_size(file_path)` (sync, L91-L95) | 装饰器: - | 说明: 获取文件大小
- `needs_restart(file_path)` (sync, L98-L101) | 装饰器: - | 说明: 判断文件更新是否需要重启
- `normalize_manifest_path(path)` (sync, L104-L106) | 装饰器: - | 说明: 规范化清单中的路径字符串
- `normalize_relative_path(path)` (sync, L109-L111) | 装饰器: - | 说明: 规范化相对路径
- `is_excluded_path(relative_path)` (sync, L114-L122) | 装饰器: - | 说明: 检查路径是否属于排除项
- `is_updatable_file(relative_path)` (sync, L125-L144) | 装饰器: - | 说明: 判断文件是否应纳入热更新清单
- `collect_updatable_files(base_dir)` (sync, L147-L166) | 装饰器: - | 说明: 自动扫描可热更新的业务文件和静态资源
- `run_git_command(base_dir, args)` (sync, L169-L177) | 装饰器: - | 说明: 执行 git 命令并返回标准输出
- `get_previous_release_tag(base_dir, current_version)` (sync, L180-L192) | 装饰器: - | 说明: 获取当前版本之前的最近一个 tag
- `load_manifest_from_tag(base_dir, tag)` (sync, L195-L231) | 装饰器: - | 说明: 从历史 tag 中加载 update_files.json
- `extract_manifest_paths(entries)` (sync, L234-L248) | 装饰器: - | 说明: 从 manifest 条目中提取路径集合
- `build_deleted_files(current_paths, previous_manifest)` (sync, L251-L267) | 装饰器: - | 说明: 基于历史 manifest 生成累积删除列表
- `build_raw_download_url(owner, repo, version, relative_path)` (sync, L270-L273) | 装饰器: - | 说明: 构建 GitHub raw 文件下载地址
- `read_version(base_dir, fallback=...)` (sync, L276-L283) | 装饰器: - | 说明: 读取版本号
- `read_repo_config()` (sync, L286-L299) | 装饰器: - | 说明: 读取 GitHub 仓库配置，优先环境变量，其次默认值
- `generate_manifest(base_dir, version=..., owner=..., repo=..., previous_manifest=...)` (sync, L302-L342) | 装饰器: - | 说明: 生成更新清单
- `print_manifest_summary(manifest)` (sync, L345-L359) | 装饰器: - | 说明: 打印清单摘要
- `main()` (sync, L362-L408) | 装饰器: - | 说明: -

## `order_event_hub.py`

- 模块说明: 无模块级docstring
- 类数量: 1
- 函数/方法数量: 6

### 类

- `OrderEventHub` (L10-L48) | 基类: `-` | 方法数: 4 | 说明: 进程内订单事件中心，按 user_id 广播订单更新。

### 函数/方法

- `OrderEventHub.__init__(self)` (sync, L13-L15) | 装饰器: - | 说明: -
- `OrderEventHub.subscribe(self, user_id, maxsize=...)` (sync, L17-L21) | 装饰器: - | 说明: -
- `OrderEventHub.unsubscribe(self, user_id, subscriber)` (sync, L23-L30) | 装饰器: - | 说明: -
- `OrderEventHub.publish(self, user_id, event)` (sync, L32-L48) | 装饰器: - | 说明: -
- `build_order_update_event(order, source=...)` (sync, L54-L60) | 装饰器: - | 说明: -
- `publish_order_update_event(order_id, source=...)` (sync, L63-L81) | 装饰器: - | 说明: -

## `order_status_handler.py`

- 模块说明: 订单状态处理器
- 类数量: 1
- 函数/方法数量: 51

### 类

- `OrderStatusHandler` (L28-L1732) | 基类: `-` | 方法数: 49 | 说明: 订单状态处理器

### 函数/方法

- `OrderStatusHandler.__init__(self)` (sync, L50-L85) | 装饰器: - | 说明: 初始化订单状态处理器
- `OrderStatusHandler.extract_order_id(self, message)` (sync, L87-L103) | 装饰器: - | 说明: 从消息中提取订单ID
- `OrderStatusHandler._extract_order_id_from_update_key(self, raw_text)` (sync, L105-L125) | 装饰器: - | 说明: -
- `OrderStatusHandler._extract_order_id_from_candidate_text(self, raw_text, source=...)` (sync, L127-L155) | 装饰器: - | 说明: -
- `OrderStatusHandler._collect_order_id_candidate_texts(self, data, root=...)` (sync, L157-L195) | 装饰器: - | 说明: -
- `OrderStatusHandler._collect_order_id_candidate_texts.add_candidate(source, value)` (sync, L161-L178) | 装饰器: - | 说明: -
- `OrderStatusHandler._collect_order_id_candidate_texts.walk_value(value, source)` (sync, L180-L192) | 装饰器: - | 说明: -
- `OrderStatusHandler._load_json_dict(self, raw_value)` (sync, L197-L206) | 装饰器: - | 说明: -
- `OrderStatusHandler._get_status_priority(self, status)` (sync, L208-L220) | 装饰器: - | 说明: -
- `OrderStatusHandler._extract_system_message_meta(self, message)` (sync, L222-L273) | 装饰器: - | 说明: -
- `OrderStatusHandler._match_system_status_from_text(self, text)` (sync, L275-L329) | 装饰器: - | 说明: -
- `OrderStatusHandler._resolve_system_message_status(self, message, send_message)` (sync, L331-L386) | 装饰器: - | 说明: -
- `OrderStatusHandler._build_message_hash(self, message)` (sync, L388-L400) | 装饰器: - | 说明: 构建待处理消息的匹配哈希。
- `OrderStatusHandler._normalize_match_text(self, value)` (sync, L402-L413) | 装饰器: - | 说明: -
- `OrderStatusHandler._normalize_item_match_value(self, value)` (sync, L415-L423) | 装饰器: - | 说明: -
- `OrderStatusHandler._normalize_pending_match_context(self, message=..., match_context=...)` (sync, L425-L450) | 装饰器: - | 说明: -
- `OrderStatusHandler._format_pending_match_context(self, match_context)` (sync, L452-L459) | 装饰器: - | 说明: -
- `OrderStatusHandler._pending_message_matches_strong_key(self, pending_msg, match_context)` (sync, L461-L469) | 装饰器: - | 说明: -
- `OrderStatusHandler._is_terminal_pending_status(self, status)` (sync, L471-L472) | 装饰器: - | 说明: -
- `OrderStatusHandler._pending_message_matches_fields(self, pending_msg, match_context, fields)` (sync, L474-L479) | 装饰器: - | 说明: -
- `OrderStatusHandler._is_pending_terminal_message_within_gap(self, pending_msg, current_timestamp_ms)` (sync, L481-L492) | 装饰器: - | 说明: -
- `OrderStatusHandler._select_terminal_pending_message_index(self, pending_messages, match_context, queue_name)` (sync, L494-L528) | 装饰器: - | 说明: -
- `OrderStatusHandler._select_pending_message_index(self, pending_messages, match_context, queue_name)` (sync, L530-L583) | 装饰器: - | 说明: -
- `OrderStatusHandler._extract_message_timestamp_ms(self, message)` (sync, L585-L606) | 装饰器: - | 说明: -
- `OrderStatusHandler._get_terminal_resolution_candidate_statuses(self)` (sync, L608-L617) | 装饰器: - | 说明: -
- `OrderStatusHandler._find_recent_orders_for_match_context(self, cookie_id, match_context, statuses, exclude_order_id=...)` (sync, L619-L641) | 装饰器: - | 说明: -
- `OrderStatusHandler._try_resolve_cancelled_message_without_order_id(self, cookie_id, msg_time, new_status, context_label, match_context)` (sync, L643-L687) | 装饰器: - | 说明: -
- `OrderStatusHandler._should_bind_pending_terminal_message(self, pending_msg, message)` (sync, L689-L709) | 装饰器: - | 说明: -
- `OrderStatusHandler._get_terminal_resolution_statuses(self, pending_status)` (sync, L711-L720) | 装饰器: - | 说明: -
- `OrderStatusHandler._pending_terminal_message_already_resolved(self, order_id, cookie_id, pending_msg, match_context)` (sync, L722-L748) | 装饰器: - | 说明: -
- `OrderStatusHandler._clear_temp_pending_update(self, temp_order_id, log_prefix=...)` (sync, L750-L756) | 装饰器: - | 说明: -
- `OrderStatusHandler.update_order_status(self, order_id, new_status, cookie_id, context=...)` (sync, L758-L891) | 装饰器: - | 说明: 更新订单状态到数据库
- `OrderStatusHandler._is_valid_status_transition(self, current_status, new_status)` (sync, L893-L914) | 装饰器: - | 说明: 检查状态转换是否合理
- `OrderStatusHandler._get_allowed_transitions(self, current_status)` (sync, L916-L928) | 装饰器: - | 说明: 获取当前状态允许转换到的状态列表
- `OrderStatusHandler._check_refund_message(self, message, send_message)` (sync, L930-L1001) | 装饰器: - | 说明: 检查退款申请消息，需要同时识别标题和按钮文本
- `OrderStatusHandler._record_status_history(self, order_id, from_status, to_status, context)` (sync, L1003-L1030) | 装饰器: - | 说明: 记录订单状态历史
- `OrderStatusHandler._get_previous_status(self, order_id, current_status=...)` (sync, L1032-L1058) | 装饰器: - | 说明: 获取订单的上一次状态（用于退款撤销时回退）
- `OrderStatusHandler._add_to_pending_updates(self, order_id, new_status, cookie_id, context)` (sync, L1060-L1081) | 装饰器: - | 说明: 添加到待处理更新队列
- `OrderStatusHandler.process_pending_updates(self, order_id)` (sync, L1083-L1120) | 装饰器: - | 说明: 处理指定订单的待处理更新
- `OrderStatusHandler.process_all_pending_updates(self)` (sync, L1122-L1139) | 装饰器: - | 说明: 处理所有待处理的更新
- `OrderStatusHandler.get_pending_updates_count(self)` (sync, L1141-L1148) | 装饰器: - | 说明: 获取待处理更新的数量
- `OrderStatusHandler.clear_old_pending_updates(self, max_age_hours=...)` (sync, L1150-L1226) | 装饰器: - | 说明: 清理过期的待处理更新
- `OrderStatusHandler.handle_system_message(self, message, send_message, cookie_id, msg_time, match_context=...)` (sync, L1228-L1351) | 装饰器: - | 说明: 处理系统消息并更新订单状态
- `OrderStatusHandler.handle_red_reminder_message(self, message, red_reminder, user_id, cookie_id, msg_time, match_context=...)` (sync, L1353-L1446) | 装饰器: - | 说明: 处理红色提醒消息并更新订单状态
- `OrderStatusHandler.handle_red_reminder_order_status(self, red_reminder, message, user_id, cookie_id, msg_time, match_context=...)` (sync, L1448-L1458) | 装饰器: - | 说明: 兼容旧调用入口，统一委托到红色提醒状态处理逻辑。
- `OrderStatusHandler.handle_auto_delivery_order_status(self, order_id, cookie_id, context=...)` (sync, L1460-L1476) | 装饰器: - | 说明: 处理自动发货时的订单状态更新
- `OrderStatusHandler.handle_order_basic_info_status(self, order_id, cookie_id, context=...)` (sync, L1478-L1494) | 装饰器: - | 说明: 处理订单基本信息保存时的状态设置
- `OrderStatusHandler.handle_order_detail_fetched_status(self, order_id, cookie_id, context=...)` (sync, L1496-L1511) | 装饰器: - | 说明: 处理订单详情拉取后的状态设置
- `OrderStatusHandler.on_order_details_fetched(self, order_id)` (sync, L1513-L1542) | 装饰器: - | 说明: 当主程序拉取到订单详情后调用此方法处理待处理的更新
- `OrderStatusHandler._process_updates_outside_lock(self, order_id, updates)` (sync, L1544-L1572) | 装饰器: - | 说明: 在锁外处理更新，避免死锁
- `OrderStatusHandler.on_order_id_extracted(self, order_id, cookie_id, message=..., match_context=...)` (sync, L1574-L1732) | 装饰器: - | 说明: 当主程序成功提取到订单ID后调用此方法处理待处理的系统消息

## `release_precheck.py`

- 模块说明: 发版前预检查工具
- 类数量: 0
- 函数/方法数量: 7

### 函数/方法

- `get_latest_tag(base_dir)` (sync, L27-L39) | 装饰器: - | 说明: 获取仓库中最新的版本 tag
- `build_file_map(manifest)` (sync, L42-L44) | 装饰器: - | 说明: 将 manifest 文件列表转换成路径索引
- `get_manifest_diff(current_manifest, previous_manifest)` (sync, L47-L73) | 装饰器: - | 说明: 比较当前 manifest 与上一个版本 manifest 的差异
- `get_git_name_status(base_dir, base_ref)` (sync, L76-L100) | 装饰器: - | 说明: 读取 git diff 的 name-status 结果
- `get_untracked_files(base_dir)` (sync, L103-L110) | 装饰器: - | 说明: 获取未跟踪文件列表
- `print_section(title, items, limit=...)` (sync, L113-L124) | 装饰器: - | 说明: 打印列表区块
- `main()` (sync, L127-L199) | 装饰器: - | 说明: -

## `reply_server.py`

- 模块说明: 无模块级docstring
- 类数量: 49
- 函数/方法数量: 243

### 类

- `LoginRequest` (L560-L566) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `LoginResponse` (L569-L576) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `ChangePasswordRequest` (L579-L581) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `RegisterRequest` (L584-L588) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `RegisterResponse` (L591-L593) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `SendCodeRequest` (L596-L599) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `SendCodeResponse` (L602-L604) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `CaptchaRequest` (L607-L608) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `CaptchaResponse` (L611-L615) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `VerifyCaptchaRequest` (L618-L620) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `VerifyCaptchaResponse` (L623-L625) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `RequestModel` (L741-L749) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `ResponseData` (L752-L753) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `ResponseModel` (L756-L758) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `SendMessageRequest` (L1907-L1912) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `SendMessageResponse` (L1915-L1917) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `CookieIn` (L2097-L2099) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `CookieStatusIn` (L2102-L2103) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `DefaultReplyIn` (L2106-L2109) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `NotificationChannelIn` (L2112-L2115) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `NotificationChannelUpdate` (L2118-L2121) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `MessageNotificationIn` (L2124-L2126) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `SystemSettingIn` (L2129-L2131) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `SystemSettingCreateIn` (L2134-L2137) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `CookieAccountInfo` (L2264-L2269) | 基类: `BaseModel` | 方法数: 0 | 说明: 账号信息更新模型
- `ProxyConfig` (L2356-L2362) | 基类: `BaseModel` | 方法数: 0 | 说明: 代理配置模型
- `TestNotificationIn` (L4029-L4031) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `NotificationTemplateIn` (L4302-L4303) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `RegistrationSettingUpdate` (L4465-L4466) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `LoginInfoSettingUpdate` (L4469-L4470) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `AutoConfirmUpdate` (L4610-L4611) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `AutoCommentUpdate` (L4614-L4615) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `CommentTemplateCreate` (L4618-L4621) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `CommentTemplateUpdate` (L4624-L4627) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `RemarkUpdate` (L4630-L4631) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `PauseDurationUpdate` (L4634-L4635) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `KeywordIn` (L5025-L5026) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `KeywordWithItemIdIn` (L5028-L5029) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `ItemSearchRequest` (L6236-L6239) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `ItemSearchMultipleRequest` (L6241-L6243) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `ItemDetailUpdate` (L6436-L6437) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `BatchDeleteRequest` (L6496-L6497) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `AIReplySettings` (L6500-L6509) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `AIConfigPreset` (L6512-L6517) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `ItemToDelete` (L7494-L7496) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `BatchDeleteRequest` (L7498-L7499) | 基类: `BaseModel` | 方法数: 0 | 说明: -
- `UpdateCheckResponse` (L8508-L8517) | 基类: `PydanticBaseModel` | 方法数: 0 | 说明: 更新检查响应
- `UpdateProgressResponse` (L8520-L8529) | 基类: `PydanticBaseModel` | 方法数: 0 | 说明: 更新进度响应
- `UpdateResultResponse` (L8532-L8539) | 基类: `PydanticBaseModel` | 方法数: 0 | 说明: 更新结果响应

### 函数/方法

- `mask_sensitive_text(text)` (sync, L127-L143) | 装饰器: - | 说明: -
- `mask_sensitive_text._mask_match(match)` (sync, L131-L138) | 装饰器: - | 说明: -
- `mask_cookie_value(cookie_value)` (sync, L146-L152) | 装饰器: - | 说明: -
- `mask_secret_value(secret_value)` (sync, L155-L161) | 装饰器: - | 说明: -
- `safe_client_error(message=...)` (sync, L164-L165) | 装饰器: - | 说明: -
- `normalize_order_status_value(status)` (sync, L168-L172) | 装饰器: - | 说明: -
- `is_sales_eligible_order_status(status)` (sync, L175-L176) | 装饰器: - | 说明: -
- `parse_order_amount_value(raw_amount)` (sync, L179-L194) | 装饰器: - | 说明: -
- `format_sse_event(event_name, data)` (sync, L197-L198) | 装饰器: - | 说明: -
- `cleanup_login_trackers()` (sync, L201-L222) | 装饰器: - | 说明: 清理过期的登录追踪记录
- `check_ip_blocked(client_ip)` (sync, L225-L253) | 装饰器: - | 说明: 检查IP是否被封禁
- `check_user_locked(username)` (sync, L256-L280) | 装饰器: - | 说明: 检查用户名是否被锁定
- `record_login_failure(client_ip, username)` (sync, L283-L329) | 装饰器: - | 说明: 记录登录失败
- `record_login_success(client_ip, username)` (sync, L332-L337) | 装饰器: - | 说明: 记录登录成功，重置计数
- `get_response_delay(client_ip)` (sync, L340-L351) | 装饰器: - | 说明: 计算响应延迟时间（失败次数越多，延迟越长）
- `is_captcha_required(client_ip)` (sync, L354-L359) | 装饰器: - | 说明: 检查是否需要验证码
- `generate_captcha_image(code)` (sync, L362-L445) | 装饰器: - | 说明: 生成验证码图片
- `generate_captcha_code(length=...)` (sync, L448-L452) | 装饰器: - | 说明: 生成验证码字符串（排除容易混淆的字符）
- `cleanup_expired_captchas()` (sync, L455-L461) | 装饰器: - | 说明: 清理过期的验证码
- `verify_login_captcha(captcha_id, captcha_code, client_ip)` (sync, L464-L492) | 装饰器: - | 说明: 验证登录验证码
- `get_ip_failure_count(client_ip)` (sync, L495-L499) | 装饰器: - | 说明: 获取IP的登录失败次数
- `cleanup_qr_check_records()` (sync, L509-L523) | 装饰器: - | 说明: 清理过期的扫码检查记录
- `load_keywords()` (sync, L526-L553) | 装饰器: - | 说明: 读取关键字→回复映射表
- `generate_token()` (sync, L628-L630) | 装饰器: - | 说明: 生成随机token
- `verify_token(credentials=...)` (sync, L633-L649) | 装饰器: - | 说明: 验证token并返回用户信息
- `verify_admin_token(credentials=...)` (sync, L652-L663) | 装饰器: - | 说明: 验证管理员token
- `require_auth(user_info=...)` (sync, L666-L670) | 装饰器: - | 说明: 需要认证的依赖，返回用户信息
- `get_current_user(user_info=...)` (sync, L673-L675) | 装饰器: - | 说明: 获取当前登录用户信息
- `get_current_user_optional(user_info=...)` (sync, L678-L680) | 装饰器: - | 说明: 获取当前用户信息（可选，不强制要求登录）
- `get_user_log_prefix(user_info=...)` (sync, L683-L687) | 装饰器: - | 说明: 获取用户日志前缀
- `require_admin(current_user=...)` (sync, L690-L696) | 装饰器: - | 说明: 要求管理员权限
- `log_with_user(level, message, user_info=...)` (sync, L699-L713) | 装饰器: - | 说明: 带用户信息的日志记录
- `match_reply(cookie_id, message)` (sync, L716-L738) | 装饰器: - | 说明: 根据 cookie_id 及消息内容匹配回复
- `start_scheduled_task_checker()` (async, L786-L789) | 装饰器: `app.on_event('startup')` | 说明: 应用启动时开启定时任务检查协程
- `log_requests(request, call_next)` (async, L794-L819) | 装饰器: `app.middleware('http')` | 说明: -
- `health_check()` (async, L837-L880) | 装饰器: `app.get('/health')` | 说明: 健康检查端点，用于Docker健康检查和负载均衡器
- `root()` (async, L885-L891) | 装饰器: `app.get('/', response_class=HTMLResponse)` | 说明: -
- `generate_captcha(request)` (async, L897-L931) | 装饰器: `app.get('/captcha/generate')` | 说明: 生成验证码图片
- `check_captcha_required(request)` (async, L935-L948) | 装饰器: `app.get('/captcha/check-required')` | 说明: 检查是否需要验证码
- `login_page()` (async, L956-L962) | 装饰器: `app.get('/login.html', response_class=HTMLResponse)` | 说明: -
- `register_page()` (async, L967-L1000) | 装饰器: `app.get('/register.html', response_class=HTMLResponse)` | 说明: -
- `admin_page()` (async, L1005-L1046) | 装饰器: `app.get('/admin', response_class=HTMLResponse)` | 说明: -
- `admin_page.get_file_version(file_path, default=...)` (sync, L1011-L1019) | 装饰器: - | 说明: 获取文件的版本号（基于修改时间）
- `login(login_request, request)` (async, L1065-L1293) | 装饰器: `app.post('/login')` | 说明: -
- `verify(user_info=...)` (async, L1298-L1306) | 装饰器: `app.get('/verify')` | 说明: -
- `logout(credentials=...)` (async, L1311-L1314) | 装饰器: `app.post('/logout')` | 说明: -
- `get_sales_data(start_date=..., end_date=..., user_info=...)` (async, L1319-L1434) | 装饰器: `app.get('/api/sales')` | 说明: 获取销售额数据
- `get_sales_summary(user_info=...)` (async, L1439-L1550) | 装饰器: `app.get('/api/sales/summary')` | 说明: 获取当日、本周和本月销售额摘要
- `get_login_security_stats(admin_user=...)` (async, L1556-L1605) | 装饰器: `app.get('/admin/security/login-stats')` | 说明: 获取登录安全统计信息（仅管理员）
- `unblock_ip(ip, admin_user=...)` (async, L1609-L1629) | 装饰器: `app.post('/admin/security/unblock-ip/{ip}')` | 说明: 解除IP封禁（仅管理员）
- `unlock_user(username, admin_user=...)` (async, L1633-L1641) | 装饰器: `app.post('/admin/security/unlock-user/{username}')` | 说明: 解除用户锁定（仅管理员）
- `add_ip_to_blacklist(ip, admin_user=...)` (async, L1645-L1649) | 装饰器: `app.post('/admin/security/blacklist-ip/{ip}')` | 说明: 将IP加入永久黑名单（仅管理员）
- `update_brute_force_config(config, admin_user=...)` (async, L1653-L1670) | 装饰器: `app.post('/admin/security/update-config')` | 说明: 更新防暴力破解配置（仅管理员）
- `change_admin_password(request, admin_user=...)` (async, L1678-L1697) | 装饰器: `app.post('/change-admin-password')` | 说明: -
- `generate_captcha(request)` (async, L1702-L1740) | 装饰器: `app.post('/generate-captcha')` | 说明: -
- `verify_captcha(request)` (async, L1745-L1765) | 装饰器: `app.post('/verify-captcha')` | 说明: -
- `send_verification_code(request)` (async, L1770-L1833) | 装饰器: `app.post('/send-verification-code')` | 说明: -
- `register(request)` (async, L1838-L1898) | 装饰器: `app.post('/register')` | 说明: -
- `verify_api_key(api_key)` (sync, L1920-L1935) | 装饰器: - | 说明: 验证API秘钥
- `send_message_api(request)` (async, L1939-L2047) | 装饰器: `app.post('/send-message', response_model=SendMessageResponse)` | 说明: 发送消息API接口（使用秘钥验证）
- `send_message_api.clean_param(param_str)` (sync, L1943-L1947) | 装饰器: - | 说明: 清理参数中的换行符
- `xianyu_reply(req)` (async, L2051-L2092) | 装饰器: `app.post('/xianyu/reply', response_model=ResponseModel)` | 说明: -
- `list_cookies(current_user=...)` (sync, L2144-L2152) | 装饰器: `app.get('/cookies')` | 说明: -
- `get_cookies_details(current_user=...)` (sync, L2156-L2189) | 装饰器: `app.get('/cookies/details')` | 说明: 获取所有Cookie的详细信息（包括值和状态）
- `add_cookie(item, current_user=...)` (sync, L2193-L2223) | 装饰器: `app.post('/cookies')` | 说明: -
- `update_cookie(cid, item, current_user=...)` (sync, L2227-L2261) | 装饰器: `app.put('/cookies/{cid}')` | 说明: -
- `update_cookie_account_info(cid, info, current_user=...)` (sync, L2273-L2314) | 装饰器: `app.post('/cookie/{cid}/account-info')` | 说明: 更新账号信息（Cookie、用户名、密码、显示浏览器设置）
- `get_cookie_account_details(cid, include_secrets=..., current_user=...)` (sync, L2318-L2351) | 装饰器: `app.get('/cookie/{cid}/details')` | 说明: 获取账号详细信息（包括用户名、密码、显示浏览器设置）
- `get_cookie_proxy_config(cid, include_secret=..., current_user=...)` (sync, L2366-L2395) | 装饰器: `app.get('/cookie/{cid}/proxy')` | 说明: 获取账号的代理配置
- `update_cookie_proxy_config(cid, config, current_user=...)` (sync, L2399-L2451) | 装饰器: `app.post('/cookie/{cid}/proxy')` | 说明: 更新账号的代理配置
- `_update_session_risk_log(session_id, status, processing_result=..., error_message=...)` (sync, L2456-L2472) | 装饰器: - | 说明: 更新登录会话关联的风控日志状态
- `_execute_password_login(session_id, account_id, account, password, show_browser, user_id, current_user)` (async, L2474-L2870) | 装饰器: - | 说明: 后台执行账号密码登录任务
- `_execute_password_login.notification_callback(message, screenshot_path=..., verification_url=..., screenshot_path_new=...)` (sync, L2495-L2635) | 装饰器: - | 说明: 人脸认证通知回调（同步）
- `_execute_password_login.notification_callback.send_face_verification_notification()` (sync, L2518-L2564) | 装饰器: - | 说明: 在后台线程中发送人脸验证通知
- `_execute_password_login.notification_callback.send_face_verification_notification()` (sync, L2581-L2626) | 装饰器: - | 说明: 在后台线程中发送人脸验证通知
- `_execute_password_login.run_login()` (sync, L2640-L2858) | 装饰器: - | 说明: -
- `_execute_password_login.run_login.refresh_cookies_task()` (async, L2745-L2764) | 装饰器: - | 说明: -
- `_execute_password_login.run_login.run_async_refresh()` (sync, L2768-L2779) | 装饰器: - | 说明: -
- `password_login(request, current_user=...)` (async, L2874-L2970) | 装饰器: `app.post('/password-login')` | 说明: 账号密码登录接口（异步，支持人脸认证）
- `check_password_login_status(session_id, current_user=...)` (async, L2974-L3069) | 装饰器: `app.get('/password-login/check/{session_id}')` | 说明: 检查账号密码登录状态
- `get_account_face_verification_screenshot(account_id, current_user=...)` (async, L3075-L3148) | 装饰器: `app.get('/face-verification/screenshot/{account_id}')` | 说明: 获取指定账号的人脸验证截图
- `delete_account_face_verification_screenshot(account_id, current_user=...)` (async, L3152-L3195) | 装饰器: `app.delete('/face-verification/screenshot/{account_id}')` | 说明: 删除指定账号的人脸验证截图
- `generate_qr_code(current_user=...)` (async, L3201-L3217) | 装饰器: `app.post('/qr-login/generate')` | 说明: 生成扫码登录二维码
- `check_qr_code_status(session_id, current_user=...)` (async, L3221-L3280) | 装饰器: `app.get('/qr-login/check/{session_id}')` | 说明: 检查扫码登录状态
- `process_qr_login_cookies(cookies, unb, current_user)` (async, L3283-L3480) | 装饰器: - | 说明: 处理扫码登录获取的Cookie - 先获取真实cookie再保存到数据库
- `_fallback_save_qr_cookie(account_id, cookies, user_id, is_new_account, current_user, error_reason)` (async, L3483-L3517) | 装饰器: - | 说明: 降级处理：当无法获取真实cookie时，保存原始扫码cookie
- `refresh_cookies_from_qr_login(request, current_user=...)` (async, L3521-L3609) | 装饰器: `app.post('/qr-login/refresh-cookies')` | 说明: 使用扫码登录获取的cookie访问指定界面获取真实cookie并存入数据库
- `reset_qr_cookie_refresh_cooldown(cookie_id, current_user=...)` (async, L3613-L3651) | 装饰器: `app.post('/qr-login/reset-cooldown/{cookie_id}')` | 说明: 重置指定账号的扫码登录Cookie刷新冷却时间
- `get_qr_cookie_refresh_cooldown_status(cookie_id, current_user=...)` (async, L3655-L3696) | 装饰器: `app.get('/qr-login/cooldown-status/{cookie_id}')` | 说明: 获取指定账号的扫码登录Cookie刷新冷却状态
- `update_cookie_status(cid, status_data, current_user=...)` (sync, L3700-L3718) | 装饰器: `app.put('/cookies/{cid}/status')` | 说明: 更新账号的启用/禁用状态
- `get_default_reply(cid, current_user=...)` (sync, L3724-L3743) | 装饰器: `app.get('/default-replies/{cid}')` | 说明: 获取指定账号的默认回复设置
- `update_default_reply(cid, reply_data, current_user=...)` (sync, L3747-L3763) | 装饰器: `app.put('/default-replies/{cid}')` | 说明: 更新指定账号的默认回复设置
- `get_all_default_replies(current_user=...)` (sync, L3767-L3780) | 装饰器: `app.get('/default-replies')` | 说明: 获取当前用户所有账号的默认回复设置
- `delete_default_reply(cid, current_user=...)` (sync, L3784-L3803) | 装饰器: `app.delete('/default-replies/{cid}')` | 说明: 删除指定账号的默认回复设置
- `clear_default_reply_records(cid, current_user=...)` (sync, L3807-L3823) | 装饰器: `app.post('/default-replies/{cid}/clear-records')` | 说明: 清空指定账号的默认回复记录
- `get_notification_channels(current_user=...)` (sync, L3829-L3836) | 装饰器: `app.get('/notification-channels')` | 说明: 获取所有通知渠道
- `create_notification_channel(channel_data, current_user=...)` (sync, L3840-L3853) | 装饰器: `app.post('/notification-channels')` | 说明: 创建通知渠道
- `get_notification_channel(channel_id, current_user=...)` (sync, L3857-L3869) | 装饰器: `app.get('/notification-channels/{channel_id}')` | 说明: 获取指定通知渠道
- `update_notification_channel(channel_id, channel_data, current_user=...)` (sync, L3873-L3892) | 装饰器: `app.put('/notification-channels/{channel_id}')` | 说明: 更新通知渠道
- `delete_notification_channel(channel_id, current_user=...)` (sync, L3896-L3909) | 装饰器: `app.delete('/notification-channels/{channel_id}')` | 说明: 删除通知渠道
- `get_all_message_notifications(current_user=...)` (sync, L3915-L3928) | 装饰器: `app.get('/message-notifications')` | 说明: 获取当前用户所有账号的消息通知配置
- `get_account_notifications(cid, current_user=...)` (sync, L3932-L3947) | 装饰器: `app.get('/message-notifications/{cid}')` | 说明: 获取指定账号的消息通知配置
- `set_message_notification(cid, notification_data, current_user=...)` (sync, L3951-L3975) | 装饰器: `app.post('/message-notifications/{cid}')` | 说明: 设置账号的消息通知
- `delete_account_notifications(cid, current_user=...)` (sync, L3979-L3996) | 装饰器: `app.delete('/message-notifications/account/{cid}')` | 说明: 删除账号的所有消息通知配置
- `delete_message_notification(notification_id, current_user=...)` (sync, L4000-L4013) | 装饰器: `app.delete('/message-notifications/{notification_id}')` | 说明: 删除消息通知配置
- `get_notification_templates(current_user=...)` (sync, L4019-L4026) | 装饰器: `app.get('/notification-templates')` | 说明: 获取所有通知模板
- `test_notification_template(data, current_user=...)` (async, L4035-L4274) | 装饰器: `app.post('/notification-templates/test')` | 说明: 发送测试通知
- `get_notification_template(template_type, current_user=...)` (sync, L4278-L4299) | 装饰器: `app.get('/notification-templates/{template_type}')` | 说明: 获取指定类型的通知模板
- `update_notification_template(template_type, data, current_user=...)` (sync, L4307-L4333) | 装饰器: `app.put('/notification-templates/{template_type}')` | 说明: 更新通知模板
- `reset_notification_template(template_type, current_user=...)` (sync, L4337-L4354) | 装饰器: `app.post('/notification-templates/{template_type}/reset')` | 说明: 重置通知模板为默认值
- `get_default_notification_template(template_type, current_user=...)` (sync, L4358-L4373) | 装饰器: `app.get('/notification-templates/{template_type}/default')` | 说明: 获取默认通知模板
- `get_system_settings(current_user=...)` (sync, L4379-L4389) | 装饰器: `app.get('/system-settings')` | 说明: 获取系统设置（排除敏感信息）
- `update_system_setting(key, setting_data, current_user=...)` (sync, L4396-L4412) | 装饰器: `app.put('/system-settings/{key}')` | 说明: 更新系统设置
- `get_registration_status()` (sync, L4418-L4441) | 装饰器: `app.get('/registration-status')` | 说明: 获取注册开关状态（公开接口，无需认证）
- `get_login_info_status()` (sync, L4445-L4462) | 装饰器: `app.get('/login-info-status')` | 说明: 获取默认登录信息显示状态（公开接口，无需认证）
- `update_registration_settings(setting_data, admin_user=...)` (sync, L4474-L4497) | 装饰器: `app.put('/registration-settings')` | 说明: 更新注册开关设置（仅管理员）
- `update_login_info_settings(setting_data, admin_user=...)` (sync, L4500-L4523) | 装饰器: `app.put('/login-info-settings')` | 说明: 更新默认登录信息显示设置（仅管理员）
- `get_login_captcha_settings(admin_user=...)` (sync, L4527-L4543) | 装饰器: `app.get('/login-captcha-settings')` | 说明: 获取登录验证码设置（仅管理员）
- `update_login_captcha_settings(setting_data, admin_user=...)` (sync, L4547-L4570) | 装饰器: `app.put('/login-captcha-settings')` | 说明: 更新登录验证码设置（仅管理员）
- `get_login_captcha_enabled()` (sync, L4575-L4584) | 装饰器: `app.get('/api/login-captcha-enabled')` | 说明: 获取登录验证码是否启用（公开接口，供登录页面判断）
- `remove_cookie(cid, current_user=...)` (sync, L4590-L4607) | 装饰器: `app.delete('/cookies/{cid}')` | 说明: -
- `update_auto_confirm(cid, update_data, current_user=...)` (sync, L4639-L4669) | 装饰器: `app.put('/cookies/{cid}/auto-confirm')` | 说明: 更新账号的自动确认发货设置
- `get_auto_confirm(cid, current_user=...)` (sync, L4673-L4695) | 装饰器: `app.get('/cookies/{cid}/auto-confirm')` | 说明: 获取账号的自动确认发货设置
- `update_auto_comment(cid, update_data, current_user=...)` (sync, L4701-L4727) | 装饰器: `app.put('/cookies/{cid}/auto-comment')` | 说明: 更新账号的自动好评设置
- `get_auto_comment(cid, current_user=...)` (sync, L4731-L4753) | 装饰器: `app.get('/cookies/{cid}/auto-comment')` | 说明: 获取账号的自动好评设置
- `get_comment_templates(cid, current_user=...)` (sync, L4757-L4778) | 装饰器: `app.get('/cookies/{cid}/comment-templates')` | 说明: 获取账号的好评模板列表
- `add_comment_template(cid, template_data, current_user=...)` (sync, L4782-L4812) | 装饰器: `app.post('/cookies/{cid}/comment-templates')` | 说明: 添加好评模板
- `update_comment_template(cid, template_id, template_data, current_user=...)` (sync, L4816-L4845) | 装饰器: `app.put('/cookies/{cid}/comment-templates/{template_id}')` | 说明: 更新好评模板
- `delete_comment_template(cid, template_id, current_user=...)` (sync, L4849-L4873) | 装饰器: `app.delete('/cookies/{cid}/comment-templates/{template_id}')` | 说明: 删除好评模板
- `activate_comment_template(cid, template_id, current_user=...)` (sync, L4877-L4901) | 装饰器: `app.put('/cookies/{cid}/comment-templates/{template_id}/activate')` | 说明: 激活指定的好评模板
- `update_cookie_remark(cid, update_data, current_user=...)` (sync, L4905-L4931) | 装饰器: `app.put('/cookies/{cid}/remark')` | 说明: 更新账号备注
- `get_cookie_remark(cid, current_user=...)` (sync, L4935-L4960) | 装饰器: `app.get('/cookies/{cid}/remark')` | 说明: 获取账号备注
- `update_cookie_pause_duration(cid, update_data, current_user=...)` (sync, L4964-L4994) | 装饰器: `app.put('/cookies/{cid}/pause-duration')` | 说明: 更新账号自动回复暂停时间
- `get_cookie_pause_duration(cid, current_user=...)` (sync, L4998-L5020) | 装饰器: `app.get('/cookies/{cid}/pause-duration')` | 说明: 获取账号自动回复暂停时间
- `get_keywords(cid, current_user=...)` (sync, L5033-L5058) | 装饰器: `app.get('/keywords/{cid}')` | 说明: -
- `get_keywords_with_item_id(cid, current_user=...)` (sync, L5062-L5090) | 装饰器: `app.get('/keywords-with-item-id/{cid}')` | 说明: 获取包含商品ID的关键词列表
- `update_keywords(cid, body, current_user=...)` (sync, L5094-L5112) | 装饰器: `app.post('/keywords/{cid}')` | 说明: -
- `update_keywords_with_item_id(cid, body, current_user=...)` (sync, L5116-L5197) | 装饰器: `app.post('/keywords-with-item-id/{cid}')` | 说明: 更新包含商品ID的关键词列表
- `get_items_list(cid, current_user=...)` (sync, L5201-L5238) | 装饰器: `app.get('/items/{cid}')` | 说明: 获取指定账号的商品列表
- `export_keywords(cid, current_user=...)` (sync, L5242-L5325) | 装饰器: `app.get('/keywords-export/{cid}')` | 说明: 导出指定账号的关键词为Excel文件
- `import_keywords(cid, file=..., current_user=...)` (async, L5329-L5416) | 装饰器: `app.post('/keywords-import/{cid}')` | 说明: 导入Excel文件中的关键词到指定账号
- `add_image_keyword(cid, keyword=..., item_id=..., image=..., current_user=...)` (async, L5420-L5496) | 装饰器: `app.post('/keywords/{cid}/image')` | 说明: 添加图片关键词
- `add_image_keyword_batch(cid, request, current_user=...)` (async, L5500-L5576) | 装饰器: `app.post('/keywords/{cid}/image-batch')` | 说明: 批量添加图片关键词（使用已上传的图片URL）
- `upload_image(image=..., current_user=...)` (async, L5580-L5614) | 装饰器: `app.post('/upload-image')` | 说明: 上传图片（用于卡券等功能）
- `get_keywords_with_type(cid, current_user=...)` (sync, L5618-L5633) | 装饰器: `app.get('/keywords-with-type/{cid}')` | 说明: 获取包含类型信息的关键词列表
- `delete_keyword_by_index(cid, index, current_user=...)` (sync, L5637-L5672) | 装饰器: `app.delete('/keywords/{cid}/{index}')` | 说明: 根据索引删除关键词
- `debug_keywords_table_info(current_user=...)` (sync, L5676-L5700) | 装饰器: `app.get('/debug/keywords-table-info')` | 说明: 调试：检查keywords表结构
- `get_cards(current_user=...)` (sync, L5705-L5713) | 装饰器: `app.get('/cards')` | 说明: 获取当前用户的卡券列表
- `create_card(card_data, current_user=...)` (sync, L5717-L5779) | 装饰器: `app.post('/cards')` | 说明: 创建新卡券
- `get_card(card_id, current_user=...)` (sync, L5783-L5794) | 装饰器: `app.get('/cards/{card_id}')` | 说明: 获取单个卡券详情
- `update_card(card_id, card_data, current_user=...)` (sync, L5798-L5842) | 装饰器: `app.put('/cards/{card_id}')` | 说明: 更新卡券
- `update_card_with_image(card_id, image=..., name=..., type=..., description=..., delay_seconds=..., enabled=..., is_multi_spec=..., spec_name=..., spec_value=..., spec_name_2=..., spec_value_2=..., current_user=...)` (async, L5846-L5918) | 装饰器: `app.put('/cards/{card_id}/image')` | 说明: 更新带图片的卡券
- `get_delivery_rules(current_user=...)` (sync, L5923-L5931) | 装饰器: `app.get('/delivery-rules')` | 说明: 获取发货规则列表
- `get_delivery_stats(current_user=...)` (sync, L5935-L5943) | 装饰器: `app.get('/delivery-rules/stats')` | 说明: 获取发货统计信息
- `get_recent_delivery_logs(limit=..., current_user=...)` (sync, L5947-L6019) | 装饰器: `app.get('/delivery-logs/recent')` | 说明: 获取最近发货日志（真实发货事件，含失败原因）
- `get_recent_delivery_logs.extract_spec_mode_context(reason)` (sync, L5952-L5980) | 装饰器: - | 说明: -
- `get_recent_delivery_logs.is_redundant_skip_log(log, successful_orders)` (sync, L5982-L5996) | 装饰器: - | 说明: -
- `create_delivery_rule(rule_data, current_user=...)` (sync, L6023-L6047) | 装饰器: `app.post('/delivery-rules')` | 说明: 创建新发货规则
- `get_delivery_rule(rule_id, current_user=...)` (sync, L6051-L6062) | 装饰器: `app.get('/delivery-rules/{rule_id}')` | 说明: 获取单个发货规则详情
- `update_delivery_rule(rule_id, rule_data, current_user=...)` (sync, L6066-L6094) | 装饰器: `app.put('/delivery-rules/{rule_id}')` | 说明: 更新发货规则
- `delete_card(card_id, current_user=...)` (sync, L6098-L6111) | 装饰器: `app.delete('/cards/{card_id}')` | 说明: 删除卡券
- `delete_delivery_rule(rule_id, current_user=...)` (sync, L6115-L6128) | 装饰器: `app.delete('/delivery-rules/{rule_id}')` | 说明: 删除发货规则
- `export_backup(current_user=...)` (sync, L6134-L6156) | 装饰器: `app.get('/backup/export')` | 说明: 导出用户备份
- `import_backup(file=..., current_user=...)` (sync, L6160-L6193) | 装饰器: `app.post('/backup/import')` | 说明: 导入用户备份
- `reload_cache(current_user=...)` (sync, L6197-L6210) | 装饰器: `app.post('/system/reload-cache')` | 说明: 重新加载系统缓存（用于手动刷新数据）
- `get_all_items(current_user=...)` (sync, L6216-L6231) | 装饰器: `app.get('/items')` | 说明: 获取当前用户的所有商品信息
- `search_items(search_request, current_user=...)` (async, L6246-L6292) | 装饰器: `app.post('/items/search')` | 说明: 搜索闲鱼商品
- `check_valid_cookies(current_user=...)` (async, L6296-L6342) | 装饰器: `app.get('/cookies/check')` | 说明: 检查是否有有效的cookies账户（必须是启用状态）
- `search_multiple_pages(search_request, current_user=...)` (async, L6345-L6390) | 装饰器: `app.post('/items/search_multiple')` | 说明: 搜索多页闲鱼商品
- `get_items_by_cookie(cookie_id, current_user=...)` (sync, L6395-L6411) | 装饰器: `app.get('/items/cookie/{cookie_id}')` | 说明: 获取指定Cookie的商品信息
- `get_item_detail(cookie_id, item_id, current_user=...)` (sync, L6415-L6433) | 装饰器: `app.get('/items/{cookie_id}/{item_id}')` | 说明: 获取商品详情
- `update_item_detail(cookie_id, item_id, update_data, current_user=...)` (sync, L6441-L6465) | 装饰器: `app.put('/items/{cookie_id}/{item_id}')` | 说明: 更新商品详情
- `delete_item_info(cookie_id, item_id, current_user=...)` (sync, L6469-L6493) | 装饰器: `app.delete('/items/{cookie_id}/{item_id}')` | 说明: 删除商品信息
- `batch_delete_items(request, current_user=...)` (sync, L6521-L6541) | 装饰器: `app.delete('/items/batch')` | 说明: 批量删除商品信息
- `get_ai_reply_settings(cookie_id, current_user=...)` (sync, L6547-L6564) | 装饰器: `app.get('/ai-reply-settings/{cookie_id}')` | 说明: 获取指定账号的AI回复设置
- `update_ai_reply_settings(cookie_id, settings, current_user=...)` (sync, L6568-L6602) | 装饰器: `app.put('/ai-reply-settings/{cookie_id}')` | 说明: 更新指定账号的AI回复设置
- `get_all_ai_reply_settings(current_user=...)` (sync, L6606-L6620) | 装饰器: `app.get('/ai-reply-settings')` | 说明: 获取当前用户所有账号的AI回复设置
- `list_ai_config_presets(current_user=...)` (sync, L6624-L6633) | 装饰器: `app.get('/ai-config-presets')` | 说明: 获取当前用户的AI配置预设列表
- `save_ai_config_preset(preset, current_user=...)` (sync, L6637-L6665) | 装饰器: `app.post('/ai-config-presets')` | 说明: 创建或更新AI配置预设
- `delete_ai_config_preset(preset_id, current_user=...)` (sync, L6669-L6685) | 装饰器: `app.delete('/ai-config-presets/{preset_id}')` | 说明: 删除AI配置预设
- `test_ai_reply(cookie_id, test_data, current_user=...)` (sync, L6689-L6731) | 装饰器: `app.post('/ai-reply-test/{cookie_id}')` | 说明: 测试AI回复功能
- `get_logs(lines=..., level=..., source=..., current_user=...)` (async, L6737-L6749) | 装饰器: `app.get('/logs')` | 说明: 获取实时系统日志
- `get_risk_control_logs(cookie_id=..., processing_status=..., limit=..., offset=..., admin_user=...)` (async, L6753-L6793) | 装饰器: `app.get('/risk-control-logs')` | 说明: 获取风控日志（管理员专用）
- `delete_risk_control_log(log_id, admin_user=...)` (async, L6797-L6816) | 装饰器: `app.delete('/admin/risk-control-logs/{log_id}')` | 说明: 删除风控日志记录（管理员专用）
- `get_log_stats(current_user=...)` (async, L6820-L6829) | 装饰器: `app.get('/logs/stats')` | 说明: 获取日志统计信息
- `clear_logs(current_user=...)` (async, L6833-L6842) | 装饰器: `app.post('/logs/clear')` | 说明: 清空日志
- `get_all_items_from_account(request, current_user=...)` (async, L6848-L6891) | 装饰器: `app.post('/items/get-all-from-account')` | 说明: 从指定账号获取所有商品信息
- `get_items_by_page(request, current_user=...)` (async, L6895-L6955) | 装饰器: `app.post('/items/get-by-page')` | 说明: 从指定账号按页获取商品信息
- `get_user_settings(current_user=...)` (sync, L6961-L6969) | 装饰器: `app.get('/user-settings')` | 说明: 获取当前用户的设置
- `update_user_setting(key, setting_data, current_user=...)` (sync, L6972-L6991) | 装饰器: `app.put('/user-settings/{key}')` | 说明: 更新用户设置
- `get_user_setting(key, current_user=...)` (sync, L6994-L7005) | 装饰器: `app.get('/user-settings/{key}')` | 说明: 获取用户特定设置
- `get_all_users(admin_user=...)` (sync, L7011-L7037) | 装饰器: `app.get('/admin/users')` | 说明: 获取所有用户信息（管理员专用）
- `delete_user(user_id, admin_user=...)` (sync, L7040-L7069) | 装饰器: `app.delete('/admin/users/{user_id}')` | 说明: 删除用户（管理员专用）
- `update_user_admin_status(user_id, is_admin, admin_user=...)` (sync, L7072-L7107) | 装饰器: `app.put('/admin/users/{user_id}/admin-status')` | 说明: 更新用户管理员状态（管理员专用）
- `get_admin_risk_control_logs(cookie_id=..., processing_status=..., limit=..., offset=..., admin_user=...)` (async, L7110-L7145) | 装饰器: `app.get('/admin/risk-control-logs')` | 说明: 获取风控日志（管理员专用）
- `get_admin_cookies(admin_user=...)` (sync, L7149-L7194) | 装饰器: `app.get('/admin/cookies')` | 说明: 获取所有Cookie信息（管理员专用）
- `get_system_logs(admin_user=..., lines=..., level=...)` (sync, L7198-L7259) | 装饰器: `app.get('/admin/logs')` | 说明: 获取系统日志（管理员专用）
- `list_log_files(admin_user=...)` (sync, L7262-L7301) | 装饰器: `app.get('/admin/log-files')` | 说明: 列出所有可用的系统日志文件
- `export_log_file(file, admin_user=...)` (sync, L7304-L7352) | 装饰器: `app.get('/admin/logs/export')` | 说明: 导出指定的日志文件
- `export_log_file.iter_file(path)` (sync, L7327-L7336) | 装饰器: - | 说明: -
- `get_system_stats(admin_user=...)` (sync, L7355-L7399) | 装饰器: `app.get('/admin/stats')` | 说明: 获取系统统计信息（管理员专用）
- `get_all_items(current_user=...)` (sync, L7404-L7419) | 装饰器: `app.get('/itemReplays')` | 说明: 获取当前用户的所有商品回复信息
- `get_items_by_cookie(cookie_id, current_user=...)` (sync, L7422-L7438) | 装饰器: `app.get('/itemReplays/cookie/{cookie_id}')` | 说明: 获取指定Cookie的商品信息
- `update_item_reply(cookie_id, item_id, data, current_user=...)` (sync, L7441-L7470) | 装饰器: `app.put('/item-reply/{cookie_id}/{item_id}')` | 说明: 更新指定账号和商品的回复内容
- `delete_item_reply(cookie_id, item_id, current_user=...)` (sync, L7473-L7492) | 装饰器: `app.delete('/item-reply/{cookie_id}/{item_id}')` | 说明: 删除指定账号cookie_id和商品item_id的商品回复
- `batch_delete_item_reply(req, current_user=...)` (async, L7502-L7522) | 装饰器: `app.delete('/item-reply/batch')` | 说明: 批量删除商品回复
- `get_item_reply(cookie_id, item_id, current_user=...)` (sync, L7525-L7549) | 装饰器: `app.get('/item-reply/{cookie_id}/{item_id}')` | 说明: 获取指定账号cookie_id和商品item_id的商品回复内容
- `download_database_backup(admin_user=...)` (sync, L7555-L7589) | 装饰器: `app.get('/admin/backup/download')` | 说明: 下载数据库备份文件（管理员专用）
- `upload_database_backup(admin_user=..., backup_file=...)` (async, L7592-L7699) | 装饰器: `app.post('/admin/backup/upload')` | 说明: 上传并恢复数据库备份文件（管理员专用）
- `list_backup_files(admin_user=...)` (sync, L7702-L7740) | 装饰器: `app.get('/admin/backup/list')` | 说明: 列出服务器上的备份文件（管理员专用）
- `get_table_data(table_name, admin_user=...)` (sync, L7746-L7780) | 装饰器: `app.get('/admin/data/{table_name}')` | 说明: 获取指定表的所有数据（管理员专用）
- `export_table_data(table_name, admin_user=...)` (sync, L7783-L7845) | 装饰器: `app.get('/admin/data/{table_name}/export')` | 说明: 导出指定表的数据为Excel文件（管理员专用）
- `delete_table_record(table_name, record_id, admin_user=...)` (sync, L7848-L7885) | 装饰器: `app.delete('/admin/data/{table_name}/{record_id}')` | 说明: 删除指定表的指定记录（管理员专用）
- `clear_table_data(table_name, admin_user=...)` (sync, L7888-L7926) | 装饰器: `app.delete('/admin/data/{table_name}')` | 说明: 清空指定表的所有数据（管理员专用）
- `update_item_multi_spec(cookie_id, item_id, spec_data, current_user=...)` (sync, L7931-L7946) | 装饰器: `app.put('/items/{cookie_id}/{item_id}/multi-spec')` | 说明: 更新商品的多规格状态
- `update_item_multi_quantity_delivery(cookie_id, item_id, delivery_data, current_user=...)` (sync, L7951-L7966) | 装饰器: `app.put('/items/{cookie_id}/{item_id}/multi-quantity-delivery')` | 说明: 更新商品的多数量发货状态
- `get_user_orders(current_user=...)` (sync, L7975-L8003) | 装饰器: `app.get('/api/orders')` | 说明: 获取当前用户的订单信息
- `stream_user_orders(current_user=...)` (sync, L8007-L8032) | 装饰器: `app.get('/api/orders/stream')` | 说明: 订单实时事件流，仅在订单页激活时使用。
- `stream_user_orders.event_generator()` (sync, L8012-L8022) | 装饰器: - | 说明: -
- `delete_user_order(order_id, current_user=...)` (sync, L8036-L8061) | 装饰器: `app.delete('/api/orders/{order_id}')` | 说明: 删除当前用户自己的订单
- `manual_deliver_order(order_id, current_user=...)` (async, L8065-L8433) | 装饰器: `app.post('/api/orders/{order_id}/deliver')` | 说明: 手动发货 - 根据订单信息匹配发货规则并发送卡券
- `manual_deliver_order.format_delivery_reason(reason, order_spec_mode=..., rule_spec_mode=..., item_config_mode=...)` (sync, L8168-L8183) | 装饰器: - | 说明: -
- `refresh_order_status(order_id, current_user=...)` (async, L8437-L8500) | 装饰器: `app.post('/api/orders/{order_id}/refresh')` | 说明: 刷新订单状态 - 从闲鱼平台获取最新订单状态
- `check_for_updates(current_user=...)` (async, L8543-L8615) | 装饰器: `app.get('/api/update/check')` | 说明: 检查是否有可用更新
- `apply_updates(current_user=...)` (async, L8619-L8653) | 装饰器: `app.post('/api/update/apply')` | 说明: 应用更新
- `get_update_progress(current_user=...)` (async, L8657-L8686) | 装饰器: `app.get('/api/update/progress')` | 说明: 获取更新进度
- `get_local_file_hashes(current_user=...)` (async, L8690-L8720) | 装饰器: `app.get('/api/update/local-hashes')` | 说明: 获取本地文件哈希值
- `cleanup_old_backups(days=..., current_user=...)` (async, L8724-L8753) | 装饰器: `app.post('/api/update/cleanup-backups')` | 说明: 清理旧的备份文件
- `get_file_changes(current_user=...)` (async, L8757-L8783) | 装饰器: `app.get('/api/update/file-changes')` | 说明: 比较当前文件与上次更新后的哈希清单
- `save_current_hashes(current_user=...)` (async, L8787-L8815) | 装饰器: `app.post('/api/update/save-hashes')` | 说明: 手动保存当前文件的哈希清单
- `get_saved_hashes(current_user=...)` (async, L8819-L8856) | 装饰器: `app.get('/api/update/saved-hashes')` | 说明: 获取上次保存的文件哈希清单
- `restart_application(current_user=...)` (async, L8860-L8913) | 装饰器: `app.post('/api/update/restart')` | 说明: 重启应用（用于更新后重启）
- `restart_application.delayed_restart()` (async, L8877-L8896) | 装饰器: - | 说明: -
- `polish_account_items(cid, current_user=...)` (async, L8919-L8942) | 装饰器: `app.post('/accounts/{cid}/polish-items')` | 说明: 擦亮指定账号的所有在售商品
- `_parse_enabled_flag(value)` (sync, L8947-L8955) | 装饰器: - | 说明: 将不同类型的 enabled 入参统一转换为 0/1
- `_parse_run_hour(value, default=...)` (sync, L8958-L8962) | 装饰器: - | 说明: -
- `_parse_random_delay(value, default=...)` (sync, L8965-L8969) | 装饰器: - | 说明: -
- `create_scheduled_task(request, current_user=...)` (async, L8972-L9028) | 装饰器: `app.post('/scheduled-tasks')` | 说明: 创建定时任务
- `list_scheduled_tasks(current_user=...)` (async, L9032-L9039) | 装饰器: `app.get('/scheduled-tasks')` | 说明: 获取定时任务列表
- `update_scheduled_task(task_id, request, current_user=...)` (async, L9043-L9101) | 装饰器: `app.put('/scheduled-tasks/{task_id}')` | 说明: 更新定时任务
- `delete_scheduled_task(task_id, current_user=...)` (async, L9105-L9120) | 装饰器: `app.delete('/scheduled-tasks/{task_id}')` | 说明: 删除定时任务
- `toggle_scheduled_task(task_id, current_user=...)` (async, L9124-L9155) | 装饰器: `app.put('/scheduled-tasks/{task_id}/toggle')` | 说明: 启用/禁用定时任务
- `scheduled_task_checker()` (async, L9160-L9205) | 装饰器: - | 说明: 每60秒检查并执行到期的定时任务

## `secure_confirm_decrypted.py`

- 模块说明: 自动确认发货模块 - 解密版本
- 类数量: 1
- 函数/方法数量: 5

### 类

- `SecureConfirm` (L14-L198) | 基类: `-` | 方法数: 5 | 说明: 自动确认发货类

### 函数/方法

- `SecureConfirm.__init__(self, session, cookies_str, cookie_id, main_instance=...)` (sync, L17-L38) | 装饰器: - | 说明: 初始化确认发货实例
- `SecureConfirm._safe_str(self, obj)` (sync, L40-L45) | 装饰器: - | 说明: 安全字符串转换
- `SecureConfirm._get_real_item_id(self)` (async, L47-L74) | 装饰器: - | 说明: 从数据库中获取一个真实的商品ID
- `SecureConfirm._update_config_cookies(self)` (async, L76-L84) | 装饰器: - | 说明: 更新数据库中的Cookie配置
- `SecureConfirm.auto_confirm(self, order_id, item_id=..., retry_count=...)` (async, L87-L198) | 装饰器: - | 说明: 自动确认发货 - 使用真实商品ID刷新token

## `secure_freeshipping_decrypted.py`

- 模块说明: 无模块级docstring
- 类数量: 1
- 函数/方法数量: 4

### 类

- `SecureFreeshipping` (L8-L136) | 基类: `-` | 方法数: 4 | 说明: -

### 函数/方法

- `SecureFreeshipping.__init__(self, session, cookies_str, cookie_id)` (sync, L9-L18) | 装饰器: - | 说明: -
- `SecureFreeshipping._safe_str(self, obj)` (sync, L20-L25) | 装饰器: - | 说明: 安全转换为字符串
- `SecureFreeshipping.update_config_cookies(self)` (async, L27-L37) | 装饰器: - | 说明: 更新数据库中的cookies
- `SecureFreeshipping.auto_freeshipping(self, order_id, item_id, buyer_id, retry_count=...)` (async, L39-L136) | 装饰器: - | 说明: 自动免拼发货 - 加密版本

## `secure_item_polish_ultra.py`

- 模块说明: 商品擦亮模块 - 超级混淆版本
- 类数量: 1
- 函数/方法数量: 3

### 类

- `pDLWZWoi` (L11-L30) | 基类: `-` | 方法数: 3 | 说明: -

### 函数/方法

- `pDLWZWoi.__init__(self)` (sync, L13-L14) | 装饰器: - | 说明: -
- `pDLWZWoi.gdVvQitT(self)` (sync, L16-L23) | 装饰器: - | 说明: -
- `pDLWZWoi.CHsKCWCD(self)` (sync, L25-L30) | 装饰器: - | 说明: 创建模块

## `utils/captcha_remote_control.py`

- 模块说明: 刮刮乐远程控制模块
- 类数量: 1
- 函数/方法数量: 11

### 类

- `CaptchaRemoteController` (L14-L363) | 基类: `-` | 方法数: 11 | 说明: 刮刮乐远程控制器

### 函数/方法

- `CaptchaRemoteController.__init__(self)` (sync, L17-L19) | 装饰器: - | 说明: -
- `CaptchaRemoteController.create_session(self, session_id, page)` (async, L21-L64) | 装饰器: - | 说明: 创建远程控制会话
- `CaptchaRemoteController._screenshot_captcha_area(self, page, captcha_info)` (async, L66-L96) | 装饰器: - | 说明: 截取整个验证码容器区域
- `CaptchaRemoteController._get_captcha_info(self, page)` (async, L98-L158) | 装饰器: - | 说明: 获取滑块验证码信息（查找整个容器）
- `CaptchaRemoteController.update_screenshot(self, session_id, quality=...)` (async, L160-L195) | 装饰器: - | 说明: 更新会话的截图（截取整个验证码容器）
- `CaptchaRemoteController.handle_mouse_event(self, session_id, event_type, x, y)` (async, L197-L238) | 装饰器: - | 说明: 处理鼠标事件
- `CaptchaRemoteController.check_completion(self, session_id)` (async, L240-L316) | 装饰器: - | 说明: 检查验证是否完成（更严格的判断）
- `CaptchaRemoteController.is_completed(self, session_id)` (sync, L318-L322) | 装饰器: - | 说明: 检查会话是否已完成
- `CaptchaRemoteController.session_exists(self, session_id)` (sync, L324-L326) | 装饰器: - | 说明: 检查会话是否存在
- `CaptchaRemoteController.close_session(self, session_id)` (async, L328-L332) | 装饰器: - | 说明: 关闭会话
- `CaptchaRemoteController.auto_refresh_screenshot(self, session_id, interval=...)` (async, L334-L363) | 装饰器: - | 说明: 自动刷新截图（优化版：按需更新）

## `utils/image_uploader.py`

- 模块说明: 图片上传器 - 负责将图片上传到闲鱼CDN
- 类数量: 1
- 函数/方法数量: 8

### 类

- `ImageUploader` (L15-L230) | 基类: `-` | 方法数: 8 | 说明: 图片上传器 - 上传图片到闲鱼CDN

### 函数/方法

- `ImageUploader.__init__(self, cookies_str)` (sync, L18-L21) | 装饰器: - | 说明: -
- `ImageUploader.create_session(self)` (async, L23-L34) | 装饰器: - | 说明: 创建HTTP会话
- `ImageUploader.close_session(self)` (async, L36-L40) | 装饰器: - | 说明: 关闭HTTP会话
- `ImageUploader._compress_image(self, image_path, max_size=..., quality=...)` (sync, L42-L94) | 装饰器: - | 说明: 压缩图片
- `ImageUploader.upload_image(self, image_path)` (async, L96-L165) | 装饰器: - | 说明: 上传图片到闲鱼CDN
- `ImageUploader._parse_upload_response(self, response_text)` (sync, L167-L223) | 装饰器: - | 说明: 解析上传响应获取图片URL
- `ImageUploader.__aenter__(self)` (async, L225-L227) | 装饰器: - | 说明: -
- `ImageUploader.__aexit__(self, exc_type, exc_val, exc_tb)` (async, L229-L230) | 装饰器: - | 说明: -

## `utils/image_utils.py`

- 模块说明: 无模块级docstring
- 类数量: 1
- 函数/方法数量: 10

### 类

- `ImageManager` (L8-L253) | 基类: `-` | 方法数: 10 | 说明: 图片管理器，负责图片的保存、压缩和访问

### 函数/方法

- `ImageManager.__init__(self, upload_dir=...)` (sync, L11-L24) | 装饰器: - | 说明: 初始化图片管理器
- `ImageManager._ensure_upload_dir(self)` (sync, L26-L33) | 装饰器: - | 说明: 确保上传目录存在
- `ImageManager.save_image(self, image_data, original_filename=...)` (sync, L35-L77) | 装饰器: - | 说明: 保存图片文件
- `ImageManager._validate_image_data(self, image_data)` (sync, L79-L112) | 装饰器: - | 说明: 验证图片数据
- `ImageManager._get_image_extension(self, image_data)` (sync, L114-L127) | 装饰器: - | 说明: 获取图片扩展名
- `ImageManager._process_image(self, image_data)` (sync, L129-L168) | 装饰器: - | 说明: 处理图片（压缩、调整尺寸等）
- `ImageManager._get_relative_path(self, file_path)` (sync, L170-L175) | 装饰器: - | 说明: 获取相对于项目根目录的路径
- `ImageManager.delete_image(self, image_path)` (sync, L177-L203) | 装饰器: - | 说明: 删除图片文件
- `ImageManager.get_image_info(self, image_path)` (sync, L205-L235) | 装饰器: - | 说明: 获取图片信息
- `ImageManager.get_image_size(self, image_path)` (sync, L237-L253) | 装饰器: - | 说明: 获取图片尺寸

## `utils/item_search.py`

- 模块说明: 闲鱼商品搜索模块
- 类数量: 1
- 函数/方法数量: 20

### 类

- `XianyuSearcher` (L42-L1509) | 基类: `-` | 方法数: 16 | 说明: 闲鱼商品搜索器 - 基于 Playwright

### 函数/方法

- `XianyuSearcher.__init__(self)` (sync, L45-L50) | 装饰器: - | 说明: -
- `XianyuSearcher._handle_scratch_captcha_manual(self, page, max_retries=..., wait_for_completion=...)` (async, L52-L157) | 装饰器: - | 说明: 人工处理刮刮乐滑块（远程控制 + 截图备份）
- `XianyuSearcher._handle_scratch_captcha_async(self, page, max_retries=...)` (async, L159-L409) | 装饰器: - | 说明: 异步处理刮刮乐类型滑块
- `XianyuSearcher.handle_slider_verification(self, page, context=..., browser=..., playwright=..., max_retries=...)` (async, L411-L623) | 装饰器: - | 说明: 通用的滑块验证处理方法
- `XianyuSearcher.safe_get(self, data, *keys, default=...)` (async, L625-L632) | 装饰器: - | 说明: 安全获取嵌套字典值
- `XianyuSearcher.get_first_valid_cookie(self)` (async, L634-L655) | 装饰器: - | 说明: 获取第一个有效的cookie
- `XianyuSearcher.set_browser_cookies(self, cookie_value)` (async, L657-L683) | 装饰器: - | 说明: 设置浏览器cookies
- `XianyuSearcher.init_browser(self)` (async, L685-L749) | 装饰器: - | 说明: 初始化浏览器（使用持久化上下文，保留缓存和cookies）
- `XianyuSearcher.close_browser(self)` (async, L751-L766) | 装饰器: - | 说明: 关闭浏览器（持久化上下文会自动保存缓存和cookies）
- `XianyuSearcher.search_items(self, keyword, page=..., page_size=...)` (async, L768-L935) | 装饰器: - | 说明: 搜索闲鱼商品 - 使用 Playwright 获取真实数据
- `XianyuSearcher.search_items.on_response(response)` (async, L798-L830) | 装饰器: - | 说明: 处理API响应，解析数据
- `XianyuSearcher._get_fallback_data(self, keyword, page, page_size)` (async, L937-L975) | 装饰器: - | 说明: 获取备选数据（模拟数据）
- `XianyuSearcher._parse_real_item(self, item_data)` (async, L977-L1070) | 装饰器: - | 说明: 解析真实的闲鱼商品数据
- `XianyuSearcher._extract_want_count(self, tags_content)` (sync, L1072-L1096) | 装饰器: - | 说明: 从标签内容中提取"人想要"的数字
- `XianyuSearcher._navigate_to_page(self, target_page)` (async, L1098-L1162) | 装饰器: - | 说明: 导航到指定页面
- `XianyuSearcher.search_multiple_pages(self, keyword, total_pages=...)` (async, L1164-L1467) | 装饰器: - | 说明: 搜索多页闲鱼商品
- `XianyuSearcher.search_multiple_pages.on_response(response)` (async, L1202-L1234) | 装饰器: - | 说明: 处理API响应，解析数据
- `XianyuSearcher._get_multiple_fallback_data(self, keyword, total_pages)` (async, L1469-L1509) | 装饰器: - | 说明: 获取多页备选数据（模拟数据）
- `search_xianyu_items(keyword, page=..., page_size=...)` (async, L1514-L1572) | 装饰器: - | 说明: 搜索闲鱼商品的便捷函数，带重试机制
- `search_multiple_pages_xianyu(keyword, total_pages=...)` (async, L1575-L1632) | 装饰器: - | 说明: 搜索多页闲鱼商品的便捷函数，带重试机制

## `utils/order_detail_fetcher.py`

- 模块说明: 闲鱼订单详情获取工具
- 类数量: 1
- 函数/方法数量: 63

### 类

- `OrderDetailFetcher` (L77-L2320) | 基类: `-` | 方法数: 56 | 说明: 闲鱼订单详情获取器

### 函数/方法

- `_normalize_cached_amount(amount)` (sync, L37-L45) | 装饰器: - | 说明: -
- `_is_coin_deduction_item_config(item_config)` (sync, L48-L53) | 装饰器: - | 说明: -
- `_should_use_cached_order(existing_order, item_config=...)` (sync, L56-L74) | 装饰器: - | 说明: -
- `OrderDetailFetcher.__init__(self, cookie_string=..., headless=..., cookie_id_for_log=...)` (sync, L83-L114) | 装饰器: - | 说明: -
- `OrderDetailFetcher.init_browser(self, headless=...)` (async, L116-L223) | 装饰器: - | 说明: 初始化浏览器
- `OrderDetailFetcher._set_cookies(self)` (async, L225-L245) | 装饰器: - | 说明: 设置Cookie
- `OrderDetailFetcher.fetch_order_detail(self, order_id, timeout=..., force_refresh=...)` (async, L247-L482) | 装饰器: - | 说明: 获取订单详情（带锁机制和数据库缓存）
- `OrderDetailFetcher._parse_sku_content(self, sku_content)` (sync, L484-L564) | 装饰器: - | 说明: 解析SKU内容，根据冒号分割规格名称和规格值
- `OrderDetailFetcher._normalize_amount_text(self, amount_text)` (sync, L566-L587) | 装饰器: - | 说明: 标准化金额文本，返回纯数字字符串（如 29.90）
- `OrderDetailFetcher._has_valid_amount(self, amount_text)` (sync, L589-L598) | 装饰器: - | 说明: 判断金额是否可解析为数字（0 也视为有效）
- `OrderDetailFetcher._parse_amount_value(self, amount_text)` (sync, L600-L607) | 装饰器: - | 说明: -
- `OrderDetailFetcher._reset_amount_capture(self, order_id)` (sync, L609-L613) | 装饰器: - | 说明: -
- `OrderDetailFetcher._clear_response_capture_handler(self)` (sync, L615-L627) | 装饰器: - | 说明: -
- `OrderDetailFetcher._register_response_capture_handler(self, order_id)` (sync, L629-L658) | 装饰器: - | 说明: -
- `OrderDetailFetcher._register_response_capture_handler._on_task_done(task)` (sync, L638-L645) | 装饰器: - | 说明: -
- `OrderDetailFetcher._register_response_capture_handler._response_handler(response)` (sync, L647-L655) | 装饰器: - | 说明: -
- `OrderDetailFetcher._wait_for_response_capture_tasks(self, timeout=...)` (async, L660-L667) | 装饰器: - | 说明: -
- `OrderDetailFetcher._try_parse_json_text(self, text)` (sync, L669-L680) | 装饰器: - | 说明: -
- `OrderDetailFetcher._is_trusted_order_detail_response_url(self, url)` (sync, L682-L688) | 装饰器: - | 说明: -
- `OrderDetailFetcher._normalize_minor_amount_value(self, amount_value)` (sync, L690-L703) | 装饰器: - | 说明: -
- `OrderDetailFetcher._payload_references_order(self, payload, order_id, url=...)` (sync, L705-L721) | 装饰器: - | 说明: -
- `OrderDetailFetcher._normalize_quantity_text(self, quantity_value)` (sync, L723-L739) | 装饰器: - | 说明: -
- `OrderDetailFetcher._extract_sku_candidates_from_payload(self, payload, path=..., depth=...)` (sync, L741-L784) | 装饰器: - | 说明: -
- `OrderDetailFetcher._score_amount_key_candidate(self, normalized_key, *, context=..., path=...)` (sync, L786-L861) | 装饰器: - | 说明: -
- `OrderDetailFetcher._append_amount_candidate(self, candidates, amount_value, source, score, *, path=..., context=...)` (sync, L863-L887) | 装饰器: - | 说明: -
- `OrderDetailFetcher._score_amount_title_candidate(self, title_text)` (sync, L889-L905) | 装饰器: - | 说明: -
- `OrderDetailFetcher._extract_amount_candidates_from_payload(self, payload, *, path=..., depth=...)` (sync, L907-L1006) | 装饰器: - | 说明: -
- `OrderDetailFetcher._process_order_detail_response(self, response, order_id)` (async, L1008-L1063) | 装饰器: - | 说明: -
- `OrderDetailFetcher._get_best_captured_amount_candidate(self)` (sync, L1065-L1085) | 装饰器: - | 说明: -
- `OrderDetailFetcher._get_best_captured_sku_candidate(self)` (sync, L1087-L1107) | 装饰器: - | 说明: -
- `OrderDetailFetcher._extract_amount_from_structured_content(self)` (async, L1109-L1165) | 装饰器: - | 说明: -
- `OrderDetailFetcher._extract_sku_from_structured_content(self)` (async, L1167-L1193) | 装饰器: - | 说明: -
- `OrderDetailFetcher._extract_amount_from_semantic_blocks(self)` (async, L1195-L1251) | 装饰器: - | 说明: -
- `OrderDetailFetcher._extract_preferred_amount_from_text(self, text)` (sync, L1253-L1288) | 装饰器: - | 说明: 从文本中提取更可信的金额，优先识别实付款等语义化字段。
- `OrderDetailFetcher._extract_coin_deduction_value_from_text(self, text)` (sync, L1290-L1309) | 装饰器: - | 说明: -
- `OrderDetailFetcher._resolve_coin_deduction_amount(self, primary_amount, primary_source, fallback_result, page_text)` (sync, L1311-L1358) | 装饰器: - | 说明: -
- `OrderDetailFetcher._get_element_amount_context(self, element)` (async, L1360-L1384) | 装饰器: - | 说明: 获取金额元素的局部上下文，用于判断当前数字是否真的是订单金额。
- `OrderDetailFetcher._extract_amount_from_selectors(self)` (async, L1386-L1445) | 装饰器: - | 说明: -
- `OrderDetailFetcher._is_datetime_like(self, text)` (sync, L1447-L1461) | 装饰器: - | 说明: 判断文本是否明显像时间/日期，而非规格。
- `OrderDetailFetcher._is_text_fallback_spec_name_like(self, spec_name)` (sync, L1463-L1502) | 装饰器: - | 说明: 校验纯文本兜底中的规格名称是否像真实SKU字段。
- `OrderDetailFetcher._is_valid_spec_candidate(self, spec_name, spec_value, *, strict=...)` (sync, L1504-L1545) | 装饰器: - | 说明: 校验规格候选是否可信，过滤备案信息/时间等误命中。
- `OrderDetailFetcher._sanitize_sku_result(self, sku_info, source=...)` (sync, L1547-L1583) | 装饰器: - | 说明: 清洗SKU结果中的可疑规格字段，避免误发。
- `OrderDetailFetcher._get_status_priority(self, status)` (sync, L1585-L1595) | 装饰器: - | 说明: -
- `OrderDetailFetcher._extract_status_matches_from_text(self, text, *, source=...)` (sync, L1597-L1675) | 装饰器: - | 说明: 从文本中提取状态命中详情，便于按来源做更保守的判定。
- `OrderDetailFetcher._extract_status_from_text(self, text, *, source=...)` (sync, L1677-L1711) | 装饰器: - | 说明: 从任意文本中提取订单状态，优先返回更可靠/更后置的状态。
- `OrderDetailFetcher._collect_texts_by_selectors(self, selectors, *, max_length=..., max_items=...)` (async, L1713-L1745) | 装饰器: - | 说明: 按选择器批量采集文本，自动去重。
- `OrderDetailFetcher._get_page_text(self)` (async, L1747-L1756) | 装饰器: - | 说明: 获取页面可读文本，失败时返回空字符串
- `OrderDetailFetcher._build_spec_candidate_identity(self, candidate)` (sync, L1758-L1765) | 装饰器: - | 说明: 构建规格候选去重键，避免同一候选重复进入兜底流程。
- `OrderDetailFetcher._classify_spec_parse_mode(self, sku_info)` (sync, L1767-L1777) | 装饰器: - | 说明: 根据当前SKU结果判断规格解析模式。
- `OrderDetailFetcher._extract_sku_from_text(self, text)` (sync, L1779-L1875) | 装饰器: - | 说明: 从页面纯文本中兜底提取金额/规格/数量
- `OrderDetailFetcher._is_order_detail_parse_success(self, sku_info, order_status)` (sync, L1877-L1883) | 装饰器: - | 说明: 判定订单详情解析是否成功（金额/规格/状态任一有效即可）
- `OrderDetailFetcher._build_parse_field_flags(self, sku_info, order_status)` (sync, L1885-L1897) | 装饰器: - | 说明: 构建解析字段完整性标记，便于统一告警日志检索。
- `OrderDetailFetcher._log_order_detail_parse_event(self, event_name, order_id, url, attempt, sku_info, order_status, level=..., error=...)` (sync, L1899-L1930) | 装饰器: - | 说明: 输出结构化的订单详情解析告警/恢复日志。
- `OrderDetailFetcher._get_order_status(self)` (async, L1932-L2034) | 装饰器: - | 说明: 从订单详情页面获取订单状态
- `OrderDetailFetcher._get_sku_content(self)` (async, L2036-L2215) | 装饰器: - | 说明: 获取并解析SKU内容，包括规格、数量和金额，支持双规格
- `OrderDetailFetcher._check_browser_status(self)` (async, L2217-L2234) | 装饰器: - | 说明: 检查浏览器状态是否正常
- `OrderDetailFetcher._ensure_browser_ready(self)` (async, L2236-L2263) | 装饰器: - | 说明: 确保浏览器准备就绪，如果不可用则重新初始化
- `OrderDetailFetcher._force_close_browser(self)` (async, L2265-L2293) | 装饰器: - | 说明: 强制关闭浏览器，忽略所有错误
- `OrderDetailFetcher.close(self)` (async, L2295-L2311) | 装饰器: - | 说明: 关闭浏览器
- `OrderDetailFetcher.__aenter__(self)` (async, L2313-L2316) | 装饰器: - | 说明: 异步上下文管理器入口
- `OrderDetailFetcher.__aexit__(self, exc_type, exc_val, exc_tb)` (async, L2318-L2320) | 装饰器: - | 说明: 异步上下文管理器出口
- `fetch_order_detail_simple(order_id, cookie_string=..., headless=..., force_refresh=..., cookie_id_for_log=...)` (async, L2324-L2417) | 装饰器: - | 说明: 简单的订单详情获取函数（优化版：先检查数据库，再初始化浏览器）
- `test()` (async, L2422-L2440) | 装饰器: - | 说明: -

## `utils/qr_login.py`

- 模块说明: 闲鱼扫码登录工具
- 类数量: 5
- 函数/方法数量: 25

### 类

- `GetLoginParamsError` (L40-L41) | 基类: `Exception` | 方法数: 0 | 说明: 获取登录参数错误
- `GetLoginQRCodeError` (L44-L45) | 基类: `Exception` | 方法数: 0 | 说明: 获取登录二维码失败
- `NotLoginError` (L48-L49) | 基类: `Exception` | 方法数: 0 | 说明: 未登录错误
- `QRLoginSession` (L52-L82) | 基类: `-` | 方法数: 3 | 说明: 二维码登录会话
- `QRLoginManager` (L85-L740) | 基类: `-` | 方法数: 21 | 说明: 二维码登录管理器

### 函数/方法

- `generate_headers()` (sync, L24-L37) | 装饰器: - | 说明: 生成请求头
- `QRLoginSession.__init__(self, session_id)` (sync, L55-L68) | 装饰器: - | 说明: -
- `QRLoginSession.is_expired(self)` (sync, L70-L72) | 装饰器: - | 说明: 检查是否过期
- `QRLoginSession.to_dict(self)` (sync, L74-L82) | 装饰器: - | 说明: 转换为字典
- `QRLoginManager.__init__(self)` (sync, L88-L102) | 装饰器: - | 说明: -
- `QRLoginManager._cookie_marshal(self, cookies)` (sync, L104-L106) | 装饰器: - | 说明: 将Cookie字典转换为字符串
- `QRLoginManager._build_browser_cookies(self, target_url, cookies)` (sync, L108-L124) | 装饰器: - | 说明: 将API会话中的Cookie转换为Playwright可用格式
- `QRLoginManager._normalize_cookie_dict(self, cookies)` (sync, L126-L143) | 装饰器: - | 说明: 将不同形式的Cookie数据统一转换为字典
- `QRLoginManager._merge_session_cookies(self, session, cookies)` (sync, L145-L153) | 装饰器: - | 说明: 合并Cookie到会话中
- `QRLoginManager._has_completed_login_cookies(self, cookie_dict)` (sync, L155-L161) | 装饰器: - | 说明: 基于关键Cookie判断是否已经完成登录
- `QRLoginManager._is_logged_in_url(self, url)` (sync, L163-L177) | 装饰器: - | 说明: 判断URL是否已经跳转到登录后的页面
- `QRLoginManager._mark_session_success(self, session, cookies, source, require_complete_cookies=...)` (sync, L179-L209) | 装饰器: - | 说明: 统一的会话成功收口，避免多条链路重复覆盖状态
- `QRLoginManager._context_cookie_dict(self, context)` (async, L211-L214) | 装饰器: - | 说明: 提取浏览器上下文中的Cookie字典
- `QRLoginManager._probe_browser_login_success(self, session, page, context)` (async, L216-L258) | 装饰器: - | 说明: 在浏览器侧兜底判断验证是否已经完成
- `QRLoginManager._launch_verification_page(self, session_id)` (async, L260-L363) | 装饰器: - | 说明: 在服务端打开验证页面并截取二维码，保持原始会话存活
- `QRLoginManager._ensure_verification_task(self, session)` (sync, L365-L370) | 装饰器: - | 说明: 确保风控验证页面任务只启动一次
- `QRLoginManager._cleanup_session_assets(self, session)` (sync, L372-L381) | 装饰器: - | 说明: 清理会话关联的截图和后台任务
- `QRLoginManager._get_mh5tk(self, session)` (async, L383-L430) | 装饰器: - | 说明: 获取m_h5_tk和m_h5_tk_enc
- `QRLoginManager._get_login_params(self, session)` (async, L432-L480) | 装饰器: - | 说明: 获取二维码登录时需要的表单参数
- `QRLoginManager.generate_qr_code(self)` (async, L482-L573) | 装饰器: - | 说明: 生成二维码
- `QRLoginManager._poll_qrcode_status(self, session)` (async, L575-L584) | 装饰器: - | 说明: 获取二维码扫描状态
- `QRLoginManager._monitor_qr_status(self, session_id)` (async, L586-L691) | 装饰器: - | 说明: 监控二维码状态
- `QRLoginManager.get_session_status(self, session_id)` (sync, L693-L718) | 装饰器: - | 说明: 获取会话状态
- `QRLoginManager.cleanup_expired_sessions(self)` (sync, L720-L730) | 装饰器: - | 说明: 清理过期会话
- `QRLoginManager.get_session_cookies(self, session_id)` (sync, L732-L740) | 装饰器: - | 说明: 获取会话Cookie

## `utils/refresh_util.py`

- 模块说明: 无模块级docstring
- 类数量: 3
- 函数/方法数量: 33

### 类

- `DrissionHandler` (L43-L1736) | 基类: `-` | 方法数: 18 | 说明: -
- `XianyuApis` (L1739-L1970) | 基类: `-` | 方法数: 5 | 说明: -
- `XianyuLive` (L1972-L2001) | 基类: `-` | 方法数: 2 | 说明: -

### 函数/方法

- `log_captcha_event(cookie_id, event_type, success=..., details=...)` (sync, L20-L40) | 装饰器: - | 说明: 简单记录滑块验证事件到txt文件
- `DrissionHandler.__init__(self, max_retries=..., is_headless=..., maximize_window=..., show_mouse_trace=...)` (sync, L44-L244) | 装饰器: - | 说明: 初始化 Drission 浏览器
- `DrissionHandler.set_cookies_from_string(self, cookies_str)` (sync, L246-L276) | 装饰器: - | 说明: 从cookies字符串设置cookies到浏览器
- `DrissionHandler.get_cookies_string(self)` (sync, L278-L296) | 装饰器: - | 说明: 获取当前浏览器的cookies并转换为字符串格式
- `DrissionHandler._slide(self)` (sync, L298-L714) | 装饰器: - | 说明: 处理滑动验证码
- `DrissionHandler._simulate_page_entry(self)` (sync, L716-L751) | 装饰器: - | 说明: 模拟用户刚进入页面时的鼠标行为
- `DrissionHandler._simulate_looking_for_captcha(self)` (sync, L753-L793) | 装饰器: - | 说明: 模拟用户寻找验证码的鼠标行为
- `DrissionHandler._simulate_approaching_slider(self, slider)` (sync, L795-L849) | 装饰器: - | 说明: 模拟用户接近滑块的自然移动过程
- `DrissionHandler._simulate_post_verification_activity(self)` (sync, L851-L912) | 装饰器: - | 说明: 模拟验证完成后的用户行为
- `DrissionHandler.ease_out_expo(self, t)` (sync, L914-L916) | 装饰器: - | 说明: 缓动函数，使滑动轨迹更自然
- `DrissionHandler.get_tracks(self, distance, target_points=...)` (sync, L918-L1110) | 装饰器: - | 说明: 生成更真实的人类滑动轨迹
- `DrissionHandler.get_cookies(self, url, existing_cookies_str=..., cookie_id=...)` (sync, L1112-L1314) | 装饰器: - | 说明: 获取页面 cookies，增加重试机制
- `DrissionHandler._calculate_slide_distance(self)` (sync, L1317-L1386) | 装饰器: - | 说明: 动态计算滑动距离，适应不同分辨率
- `DrissionHandler._inject_mouse_trace_visualization(self)` (sync, L1388-L1605) | 装饰器: - | 说明: 注入鼠标轨迹可视化代码
- `DrissionHandler._javascript_maximize(self)` (sync, L1607-L1643) | 装饰器: - | 说明: 使用JavaScript尝试最大化窗口
- `DrissionHandler._force_maximize_windows(self)` (sync, L1645-L1694) | 装饰器: - | 说明: 使用Windows API强制最大化浏览器窗口
- `DrissionHandler._force_maximize_windows.enum_windows_callback(hwnd, windows)` (sync, L1658-L1667) | 装饰器: - | 说明: -
- `DrissionHandler._detect_captcha(self)` (sync, L1696-L1698) | 装饰器: - | 说明: 检测页面是否被拦截
- `DrissionHandler.adjust_y_offset_settings(self, y_drift_range=..., shake_range=..., fast_move_multiplier=..., directional_range=..., max_y_offset=...)` (sync, L1700-L1731) | 装饰器: - | 说明: 调整垂直偏移量设置
- `DrissionHandler.close(self)` (sync, L1733-L1736) | 装饰器: - | 说明: 关闭浏览器
- `XianyuApis.__init__(self)` (sync, L1740-L1758) | 装饰器: - | 说明: -
- `XianyuApis.clear_duplicate_cookies(self)` (sync, L1760-L1779) | 装饰器: - | 说明: 清理重复的cookies
- `XianyuApis.hasLogin(self, retry_count=...)` (sync, L1781-L1831) | 装饰器: - | 说明: 调用hasLogin.do接口进行登录状态检查
- `XianyuApis.get_token(self, device_id, retry_count=...)` (sync, L1833-L1906) | 装饰器: - | 说明: -
- `XianyuApis.get_item_info(self, item_id, retry_count=...)` (sync, L1908-L1970) | 装饰器: - | 说明: 获取商品信息，自动处理token失效的情况
- `XianyuLive.__init__(self, cookies_str)` (sync, L1973-L1980) | 装饰器: - | 说明: -
- `XianyuLive.refresh_token(self)` (async, L1982-L2001) | 装饰器: - | 说明: 刷新token
- `trans_cookies(cookies_str)` (sync, L2004-L2014) | 装饰器: - | 说明: 解析cookie字符串为字典
- `generate_mid()` (sync, L2017-L2022) | 装饰器: - | 说明: 生成mid
- `generate_uuid()` (sync, L2025-L2028) | 装饰器: - | 说明: 生成uuid
- `generate_device_id(user_id)` (sync, L2031-L2053) | 装饰器: - | 说明: 生成设备ID
- `generate_sign(t, token, data)` (sync, L2056-L2064) | 装饰器: - | 说明: 生成签名
- `refresh_token(cookies_str)` (async, L2068-L2077) | 装饰器: - | 说明: -

## `utils/slider_patch.py`

- 模块说明: 滑块验证模块补丁
- 类数量: 0
- 函数/方法数量: 20

### 函数/方法

- `send_notification(user_id, title, message, notification_type=...)` (sync, L12-L335) | 装饰器: - | 说明: 发送通知的公共方法（支持多种通知渠道）
- `send_notification.send_notifications_async()` (async, L51-L315) | 装饰器: - | 说明: -
- `send_notification.send_notifications_async.send_email_sync()` (sync, L112-L121) | 装饰器: - | 说明: -
- `_handle_slider_verification(page, user_id, max_attempts=...)` (sync, L338-L877) | 装饰器: - | 说明: 检测并处理滑块验证（支持有限次数重试）
- `patch_check_date_validity()` (sync, L879-L981) | 装饰器: - | 说明: 猴子补丁：替换 _check_date_validity 方法
- `patch_check_date_validity.new_check_date_validity(self)` (sync, L903-L966) | 装饰器: - | 说明: 新的日期有效性检查方法
- `_execute_slider_drag(page, slider_element, distance, user_id=...)` (sync, L986-L1221) | 装饰器: - | 说明: 执行滑块拖动的核心逻辑（可复用）
- `_execute_slider_drag.generate_optimized_trajectory(distance)` (sync, L1015-L1087) | 装饰器: - | 说明: 生成优化的人类滑动轨迹（基于高成功率JS代码逻辑）
- `patch_simulate_slide()` (sync, L1224-L1577) | 装饰器: - | 说明: 猴子补丁：替换 simulate_slide 方法以提高成功率
- `patch_simulate_slide.generate_optimized_trajectory(distance)` (sync, L1250-L1322) | 装饰器: - | 说明: 生成优化的人类滑动轨迹（基于高成功率JS代码逻辑）
- `patch_simulate_slide.patched_simulate_slide(self, slider_button, trajectory)` (sync, L1324-L1562) | 装饰器: - | 说明: 优化的滑动模拟方法
- `_find_frame_with_login(page, selectors, user_id)` (sync, L1580-L1618) | 装饰器: - | 说明: 查找包含登录元素的frame
- `_detect_slider_verification_in_page(page_or_frame, user_id)` (sync, L1621-L1672) | 装饰器: - | 说明: 检测是否存在滑块验证（检测当前frame和所有子frame）
- `_detect_qr_code_verification(page, user_id)` (sync, L1675-L1722) | 装饰器: - | 说明: 检测是否存在二维码/人脸验证
- `_check_login_error(page, user_id)` (sync, L1725-L1778) | 装饰器: - | 说明: 检测登录是否出现错误（如账密错误）
- `_check_login_success_by_element(page_or_context, user_id)` (sync, L1781-L1843) | 装饰器: - | 说明: 通过检测页面元素来判断登录是否成功
- `_send_qr_verification_notification(cookie_id, qr_url)` (sync, L1846-L1871) | 装饰器: - | 说明: 发送二维码/人脸验证通知
- `patch_login_with_password_headful()` (sync, L1874-L2412) | 装饰器: - | 说明: 猴子补丁：重写 login_with_password_headful 方法
- `patch_login_with_password_headful.patched_login_with_password_headful(self, account, password, show_browser)` (sync, L1899-L2397) | 装饰器: - | 说明: 重写的密码登录方法
- `apply_patches()` (sync, L2415-L2424) | 装饰器: - | 说明: 应用所有补丁

## `utils/time_utils.py`

- 模块说明: 无模块级docstring
- 类数量: 0
- 函数/方法数量: 7

### 函数/方法

- `get_local_now()` (sync, L12-L14) | 装饰器: - | 说明: 返回当前北京时间。
- `parse_db_timestamp(value)` (sync, L17-L34) | 装饰器: - | 说明: 将数据库时间字符串按 UTC 解析为 datetime。
- `to_db_utc_string(value)` (sync, L37-L43) | 装饰器: - | 说明: 将 datetime 转成数据库使用的 UTC 时间字符串。
- `local_date_to_utc_start(date_str)` (sync, L46-L56) | 装饰器: - | 说明: 将北京时间日期转成 UTC 起始时间字符串。
- `local_date_to_utc_end_exclusive(date_str)` (sync, L59-L69) | 装饰器: - | 说明: 将北京时间日期转成次日零点的 UTC 时间字符串。
- `utc_timestamp_to_local_date_string(value)` (sync, L72-L77) | 装饰器: - | 说明: 将 UTC 时间字符串转换为北京时间日期字符串。
- `utc_timestamp_to_local_datetime(value)` (sync, L80-L85) | 装饰器: - | 说明: 将 UTC 时间字符串转换为北京时间 datetime。

## `utils/xianyu_slider_stealth.py`

- 模块说明: 闲鱼滑块验证 - 增强反检测版本
- 类数量: 7
- 函数/方法数量: 77

### 类

- `AdaptiveStrategyManager` (L157-L439) | 基类: `-` | 方法数: 9 | 说明: 自适应策略管理器 - 基于多臂老虎机算法动态调整策略权重
- `SliderConcurrencyManager` (L448-L553) | 基类: `-` | 方法数: 8 | 说明: 滑块验证并发管理器
- `RetryStrategyStats` (L559-L652) | 基类: `-` | 方法数: 7 | 说明: 重试策略成功率统计管理器
- `XianyuSliderStealth` (L657-L5878) | 基类: `-` | 方法数: 40 | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame` (L4084-L4092) | 基类: `-` | 方法数: 6 | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame` (L4099-L4107) | 基类: `-` | 方法数: 6 | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame` (L4175-L4182) | 基类: `-` | 方法数: 6 | 说明: -

### 函数/方法

- `AdaptiveStrategyManager.__new__(cls)` (sync, L162-L168) | 装饰器: - | 说明: -
- `AdaptiveStrategyManager.__init__(self)` (sync, L170-L191) | 装饰器: - | 说明: -
- `AdaptiveStrategyManager._load_stats(self)` (sync, L193-L203) | 装饰器: - | 说明: 加载历史统计数据
- `AdaptiveStrategyManager._save_stats(self)` (sync, L205-L216) | 装饰器: - | 说明: 保存统计数据
- `AdaptiveStrategyManager.record_result(self, strategy_name, success)` (sync, L218-L246) | 装饰器: - | 说明: 记录策略使用结果
- `AdaptiveStrategyManager._auto_adjust_weights(self)` (sync, L248-L307) | 装饰器: - | 说明: 自动调整策略权重（基于成功率）
- `AdaptiveStrategyManager.get_dynamic_weights(self, attempt=...)` (sync, L309-L333) | 装饰器: - | 说明: 获取动态权重（结合尝试次数调整）
- `AdaptiveStrategyManager.check_and_cleanup_history(self, user_id, history_file)` (sync, L335-L421) | 装饰器: - | 说明: 检查并自动清理历史数据
- `AdaptiveStrategyManager.get_stats_summary(self)` (sync, L423-L439) | 装饰器: - | 说明: 获取统计摘要
- `SliderConcurrencyManager.__new__(cls)` (sync, L453-L459) | 装饰器: - | 说明: -
- `SliderConcurrencyManager.__init__(self)` (sync, L461-L469) | 装饰器: - | 说明: -
- `SliderConcurrencyManager.can_start_instance(self, user_id)` (sync, L471-L474) | 装饰器: - | 说明: 检查是否可以启动新实例
- `SliderConcurrencyManager.wait_for_slot(self, user_id, timeout=...)` (sync, L476-L507) | 装饰器: - | 说明: 等待可用槽位
- `SliderConcurrencyManager.register_instance(self, user_id, instance)` (sync, L509-L518) | 装饰器: - | 说明: 注册实例
- `SliderConcurrencyManager.unregister_instance(self, user_id)` (sync, L520-L527) | 装饰器: - | 说明: 注销实例
- `SliderConcurrencyManager._extract_pure_user_id(self, user_id)` (sync, L529-L542) | 装饰器: - | 说明: 提取纯用户ID（移除时间戳部分）
- `SliderConcurrencyManager.get_stats(self)` (sync, L544-L553) | 装饰器: - | 说明: 获取统计信息
- `RetryStrategyStats.__new__(cls)` (sync, L564-L570) | 装饰器: - | 说明: -
- `RetryStrategyStats.__init__(self)` (sync, L572-L584) | 装饰器: - | 说明: -
- `RetryStrategyStats._load_stats(self)` (sync, L586-L595) | 装饰器: - | 说明: 从文件加载统计数据
- `RetryStrategyStats._save_stats(self)` (sync, L597-L604) | 装饰器: - | 说明: 保存统计数据到文件
- `RetryStrategyStats.record_attempt(self, attempt, strategy_type, success)` (sync, L606-L626) | 装饰器: - | 说明: 记录一次尝试结果
- `RetryStrategyStats.get_stats_summary(self)` (sync, L628-L641) | 装饰器: - | 说明: 获取统计摘要
- `RetryStrategyStats.log_summary(self)` (sync, L643-L652) | 装饰器: - | 说明: 输出统计摘要到日志
- `XianyuSliderStealth.__init__(self, user_id=..., enable_learning=..., headless=...)` (sync, L659-L710) | 装饰器: - | 说明: -
- `XianyuSliderStealth._check_date_validity(self)` (sync, L712-L736) | 装饰器: - | 说明: 检查日期有效性
- `XianyuSliderStealth.init_browser(self)` (sync, L738-L874) | 装饰器: - | 说明: 初始化浏览器 - 增强反检测版本
- `XianyuSliderStealth._cleanup_on_init_failure(self)` (sync, L876-L904) | 装饰器: - | 说明: 初始化失败时的清理
- `XianyuSliderStealth._load_success_history(self)` (sync, L906-L929) | 装饰器: - | 说明: 加载历史成功数据（带自动清理）
- `XianyuSliderStealth._save_success_record(self, trajectory_data)` (sync, L931-L1012) | 装饰器: - | 说明: 保存成功记录（增强版 - 记录所有随机参数用于学习优化）
- `XianyuSliderStealth._optimize_trajectory_params(self)` (sync, L1014-L1357) | 装饰器: - | 说明: 基于历史成功数据优化轨迹参数（增强版 - 智能学习）
- `XianyuSliderStealth._optimize_trajectory_params.safe_avg(values)` (sync, L1034-L1035) | 装饰器: - | 说明: -
- `XianyuSliderStealth._optimize_trajectory_params.safe_std(values)` (sync, L1037-L1042) | 装饰器: - | 说明: -
- `XianyuSliderStealth._optimize_trajectory_params.safe_percentile(values, percentile)` (sync, L1044-L1050) | 装饰器: - | 说明: 计算百分位数
- `XianyuSliderStealth._get_cookies_after_success(self)` (sync, L1359-L1413) | 装饰器: - | 说明: 滑块验证成功后获取cookie
- `XianyuSliderStealth._save_cookies_to_file(self, cookies)` (sync, L1415-L1430) | 装饰器: - | 说明: 保存cookie到文件
- `XianyuSliderStealth._get_random_browser_features(self)` (sync, L1432-L1474) | 装饰器: - | 说明: 获取随机浏览器特征
- `XianyuSliderStealth._get_stealth_script(self, browser_features)` (sync, L1476-L1892) | 装饰器: - | 说明: 获取增强反检测脚本
- `XianyuSliderStealth._bezier_curve(self, p0, p1, p2, p3, t)` (sync, L1894-L1896) | 装饰器: - | 说明: 三次贝塞尔曲线 - 生成更自然的轨迹
- `XianyuSliderStealth._easing_function(self, t, mode=...)` (sync, L1898-L1909) | 装饰器: - | 说明: 缓动函数 - 模拟真实人类滑动的速度变化
- `XianyuSliderStealth._generate_physics_trajectory(self, distance)` (sync, L1911-L1934) | 装饰器: - | 说明: 基于物理加速度模型生成轨迹 - 极速模式（增强随机性）
- `XianyuSliderStealth.generate_human_trajectory(self, distance, attempt=...)` (sync, L1936-L2081) | 装饰器: - | 说明: 生成人类化滑动轨迹 - 只使用极速物理模型（带智能学习+失败后增加扰动）
- `XianyuSliderStealth._select_exploration_strategy(self, attempt)` (sync, L2083-L2154) | 装饰器: - | 说明: 🎰 探索策略选择（机器学习多臂老虎机思想 + 自适应权重）
- `XianyuSliderStealth._generate_physics_trajectory_with_params(self, distance, overshoot_ratio, steps, base_delay, acceleration_curve, y_jitter_max)` (sync, L2156-L2273) | 装饰器: - | 说明: 使用指定参数生成物理轨迹（用于参数记录和复现）
- `XianyuSliderStealth.simulate_slide(self, slider_button, trajectory)` (sync, L2275-L2600) | 装饰器: - | 说明: 模拟滑动 - 优化版本（增强随机性+智能学习）
- `XianyuSliderStealth._simulate_human_page_behavior(self)` (sync, L2602-L2605) | 装饰器: - | 说明: 模拟人类在验证页面的前置行为 - 极速模式已禁用
- `XianyuSliderStealth.find_slider_elements(self, fast_mode=...)` (sync, L2607-L3142) | 装饰器: - | 说明: 查找滑块元素（支持在主页面和所有frame中查找）
- `XianyuSliderStealth.is_scratch_captcha(self)` (sync, L3144-L3165) | 装饰器: - | 说明: 检测是否为刮刮乐类型验证码
- `XianyuSliderStealth.calculate_slide_distance(self, slider_button, slider_track)` (sync, L3167-L3255) | 装饰器: - | 说明: 计算滑动距离 - 增强精度，支持刮刮乐
- `XianyuSliderStealth.check_verification_success_fast(self, slider_button)` (sync, L3257-L3372) | 装饰器: - | 说明: 检查验证结果 - 极速模式
- `XianyuSliderStealth.check_verification_success_fast.check_container_status()` (sync, L3286-L3328) | 装饰器: - | 说明: 检查容器状态，返回(存在, 可见)
- `XianyuSliderStealth.check_page_changed(self)` (sync, L3374-L3399) | 装饰器: - | 说明: 检查页面是否改变
- `XianyuSliderStealth.check_verification_failure(self)` (sync, L3401-L3476) | 装饰器: - | 说明: 检查验证失败提示
- `XianyuSliderStealth._analyze_failure(self, attempt, slide_distance, trajectory_data)` (sync, L3478-L3499) | 装饰器: - | 说明: 分析失败原因并记录
- `XianyuSliderStealth.click_to_reset_slider(self)` (sync, L3501-L3566) | 装饰器: - | 说明: 点击失败提示区域以重置滑块
- `XianyuSliderStealth.solve_slider(self, max_retries=..., fast_mode=...)` (sync, L3568-L3706) | 装饰器: - | 说明: 处理滑块验证（极速模式 + 自适应策略）
- `XianyuSliderStealth.close_browser(self)` (sync, L3708-L3765) | 装饰器: - | 说明: 安全关闭浏览器并清理资源
- `XianyuSliderStealth.__del__(self)` (sync, L3767-L3776) | 装饰器: - | 说明: 析构函数，确保资源释放（保险机制）
- `XianyuSliderStealth._check_login_success_by_element(self, page)` (sync, L3780-L3828) | 装饰器: - | 说明: 通过页面元素检测登录是否成功
- `XianyuSliderStealth._check_login_error(self, page)` (sync, L3830-L3881) | 装饰器: - | 说明: 检测登录是否出现错误（如账密错误）
- `XianyuSliderStealth._detect_verification_type(self, frame)` (sync, L3883-L3949) | 装饰器: - | 说明: 检测 iframe 内的具体验证类型
- `XianyuSliderStealth._detect_qr_code_verification(self, page)` (sync, L3951-L4311) | 装饰器: - | 说明: 检测是否存在二维码/人脸验证（排除滑块验证）
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__init__(self, original_frame, verify_type, verify_url=..., screenshot_path=...)` (sync, L4085-L4089) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__getattr__(self, name)` (sync, L4091-L4092) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__init__(self, original_frame, verify_type, verify_url=..., screenshot_path=...)` (sync, L4100-L4104) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__getattr__(self, name)` (sync, L4106-L4107) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__init__(self, original_frame, verify_url, screenshot_path=...)` (sync, L4176-L4179) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__getattr__(self, name)` (sync, L4181-L4182) | 装饰器: - | 说明: -
- `XianyuSliderStealth._get_face_verification_url(self, frame)` (sync, L4313-L4431) | 装饰器: - | 说明: 在alibaba-login-box frame中，点击'其他验证方式'，然后找到'通过拍摄脸部'的验证按钮，获取链接
- `XianyuSliderStealth.login_with_password_playwright(self, account, password, show_browser=..., notification_callback=...)` (sync, L4433-L5399) | 装饰器: - | 说明: 使用Playwright进行密码登录（新方法，替代DrissionPage）
- `XianyuSliderStealth.login_with_password_playwright.run_async_callback()` (sync, L5159-L5172) | 装饰器: - | 说明: -
- `XianyuSliderStealth.login_with_password_headful(self, account=..., password=..., show_browser=...)` (sync, L5401-L5768) | 装饰器: - | 说明: 通过浏览器进行密码登录并获取Cookie (使用DrissionPage)
- `XianyuSliderStealth.run(self, url)` (sync, L5770-L5848) | 装饰器: - | 说明: 运行主流程，返回(成功状态, cookie数据)
- `XianyuSliderStealth.async_run(self, url)` (async, L5850-L5873) | 装饰器: - | 说明: 异步运行主流程，返回(成功状态, cookie数据)
- `XianyuSliderStealth.async_run._run_in_thread()` (sync, L5857-L5870) | 装饰器: - | 说明: 在独立线程中运行同步代码
- `XianyuSliderStealth._async_close_browser(self)` (async, L5875-L5878) | 装饰器: - | 说明: 异步版本的清理方法（兼容性保留，实际清理由同步 run 方法完成）
- `get_slider_stats()` (sync, L5880-L5882) | 装饰器: - | 说明: 获取滑块验证并发统计信息

## `utils/xianyu_utils.py`

- 模块说明: 无模块级docstring
- 类数量: 1
- 函数/方法数量: 26

### 类

- `MessagePackDecoder` (L121-L325) | 基类: `-` | 方法数: 18 | 说明: MessagePack解码器的纯Python实现

### 函数/方法

- `get_js_path()` (sync, L17-L22) | 装饰器: - | 说明: 获取JavaScript文件的路径
- `trans_cookies(cookies_str)` (sync, L58-L68) | 装饰器: - | 说明: 将cookies字符串转换为字典
- `generate_mid()` (sync, L71-L76) | 装饰器: - | 说明: 生成mid
- `generate_uuid()` (sync, L79-L82) | 装饰器: - | 说明: 生成uuid
- `generate_device_id(user_id)` (sync, L85-L107) | 装饰器: - | 说明: 生成设备ID
- `generate_sign(t, token, data)` (sync, L110-L118) | 装饰器: - | 说明: 生成签名
- `MessagePackDecoder.__init__(self, data)` (sync, L124-L127) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_byte(self)` (sync, L129-L134) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_bytes(self, count)` (sync, L136-L141) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_uint8(self)` (sync, L143-L144) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_uint16(self)` (sync, L146-L147) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_uint32(self)` (sync, L149-L150) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_uint64(self)` (sync, L152-L153) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_int8(self)` (sync, L155-L156) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_int16(self)` (sync, L158-L159) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_int32(self)` (sync, L161-L162) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_int64(self)` (sync, L164-L165) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_float32(self)` (sync, L167-L168) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_float64(self)` (sync, L170-L171) | 装饰器: - | 说明: -
- `MessagePackDecoder.read_string(self, length)` (sync, L173-L174) | 装饰器: - | 说明: -
- `MessagePackDecoder.decode_value(self)` (sync, L176-L308) | 装饰器: - | 说明: 解码单个MessagePack值
- `MessagePackDecoder.decode_array(self, size)` (sync, L310-L312) | 装饰器: - | 说明: 解码数组
- `MessagePackDecoder.decode_map(self, size)` (sync, L314-L321) | 装饰器: - | 说明: 解码字典
- `MessagePackDecoder.decode(self)` (sync, L323-L325) | 装饰器: - | 说明: 解码整个MessagePack数据
- `decrypt(data)` (sync, L328-L372) | 装饰器: - | 说明: 解密消息数据
- `decrypt.json_serializer(obj)` (sync, L361-L364) | 装饰器: - | 说明: -

