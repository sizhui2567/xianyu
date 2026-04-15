# Python 函数与类目录

- 生成时间: 2026-04-04 02:49:29
- Python 文件数: 18
- 函数/方法总数: 387
- 类总数: 31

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

## `tools/generate_grouped_api_architecture.py`

- 模块说明: Generate grouped API architecture document.
- 类数量: 1
- 函数/方法数量: 5

### 类

- `Endpoint` (L18-L23) | 基类: `-` | 方法数: 0 | 说明: -

### 函数/方法

- `parse_api_markdown(path)` (sync, L29-L46) | 装饰器: - | 说明: -
- `group_endpoint(path)` (sync, L49-L93) | 装饰器: - | 说明: -
- `quote_md(text)` (sync, L96-L97) | 装饰器: - | 说明: -
- `render_group_table(group_name, endpoints)` (sync, L100-L114) | 装饰器: - | 说明: -
- `main()` (sync, L117-L156) | 装饰器: - | 说明: -

## `tools/generate_project_analysis.py`

- 模块说明: Generate comprehensive project analysis docs:
- 类数量: 4
- 函数/方法数量: 21

### 类

- `FunctionInfo` (L210-L219) | 基类: `-` | 方法数: 0 | 说明: -
- `ClassInfo` (L223-L230) | 基类: `-` | 方法数: 0 | 说明: -
- `ApiInfo` (L234-L240) | 基类: `-` | 方法数: 0 | 说明: -
- `PythonAnalyzer` (L243-L331) | 基类: `ast.NodeVisitor` | 方法数: 6 | 说明: -

### 函数/方法

- `safe_read_text(path)` (sync, L68-L74) | 装饰器: - | 说明: -
- `is_probably_text(path)` (sync, L77-L90) | 装饰器: - | 说明: -
- `get_git_tracked_files(root)` (sync, L93-L97) | 装饰器: - | 说明: -
- `first_markdown_heading(text)` (sync, L100-L105) | 装饰器: - | 说明: -
- `first_nonempty_line(text)` (sync, L108-L113) | 装饰器: - | 说明: -
- `infer_file_role(rel_path, content)` (sync, L116-L160) | 装饰器: - | 说明: -
- `get_signature(node)` (sync, L163-L199) | 装饰器: - | 说明: -
- `get_signature.fmt_arg(a, default=...)` (sync, L169-L173) | 装饰器: - | 说明: -
- `ast_unparse(node)` (sync, L202-L206) | 装饰器: - | 说明: -
- `PythonAnalyzer.__init__(self, file_path)` (sync, L244-L249) | 装饰器: - | 说明: -
- `PythonAnalyzer.visit_ClassDef(self, node)` (sync, L251-L268) | 装饰器: - | 说明: -
- `PythonAnalyzer._record_function(self, node)` (sync, L270-L289) | 装饰器: - | 说明: -
- `PythonAnalyzer._extract_api(self, node, decorators)` (sync, L291-L319) | 装饰器: - | 说明: -
- `PythonAnalyzer.visit_FunctionDef(self, node)` (sync, L321-L325) | 装饰器: - | 说明: -
- `PythonAnalyzer.visit_AsyncFunctionDef(self, node)` (sync, L327-L331) | 装饰器: - | 说明: -
- `parse_python_file(root, rel_path)` (sync, L334-L356) | 装饰器: - | 说明: -
- `extract_ts_functions(text)` (sync, L359-L380) | 装饰器: - | 说明: -
- `file_stats(path, content)` (sync, L383-L386) | 装饰器: - | 说明: -
- `write_text(path, text)` (sync, L389-L391) | 装饰器: - | 说明: -
- `build_docs(root)` (sync, L394-L651) | 装饰器: - | 说明: -
- `main()` (sync, L654-L657) | 装饰器: - | 说明: -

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

## `utils/goofish_replicate_publisher.py`

- 模块说明: 无模块级docstring
- 类数量: 2
- 函数/方法数量: 41

### 类

- `GoofishReplicateError` (L16-L17) | 基类: `Exception` | 方法数: 0 | 说明: 濠㈣泛绉撮崺銏ゅ矗閹存繄婵炵繝鑳堕埢濂告煥濞嗘帡濡
- `GoofishReplicatePublisher` (L20-L1248) | 基类: `-` | 方法数: 39 | 说明: 閻忓繐妫欏闈涒攦閹版珜闁告繀妞掓穱濠囧箒瀹曟劙鎳涙慨鈺傜箙閸樻牠宕氭导瀛橈紳濡ゅ摜鍘у畷鐘碘偓纭呮硾瑜板倻鏁崘鈧濡

### 函数/方法

- `GoofishReplicatePublisher.__init__(self, cookie_string, cookie_id=..., headless=...)` (sync, L90-L105) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._env_bool(name, default)` (sync, L108-L114) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._env_int(name, default)` (sync, L117-L122) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._env_float(name, default)` (sync, L125-L130) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._merge_selector_config(cls, base, override)` (sync, L133-L142) | 装饰器: `classmethod` | 说明: -
- `GoofishReplicatePublisher._load_selector_overrides(cls)` (sync, L145-L159) | 装饰器: `classmethod` | 说明: -
- `GoofishReplicatePublisher._emit_progress(self, callback, message)` (async, L161-L170) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._parse_cookie_string(cookie_string)` (sync, L173-L191) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._init_browser(self)` (async, L193-L221) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher.close(self)` (async, L223-L253) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._bind_page_runtime(self, page)` (async, L255-L261) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._handle_dialog(self, dialog)` (async, L263-L274) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._handle_new_page(self, new_page)` (async, L276-L288) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._sync_active_page(self)` (async, L290-L308) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._normalize_text(value)` (sync, L311-L312) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._to_float(value)` (sync, L315-L323) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._format_price(value)` (sync, L326-L330) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._normalize_url(url)` (sync, L333-L343) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._build_image_url_candidates(image_url)` (sync, L346-L392) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._build_image_url_candidates._add_candidate(value)` (sync, L353-L360) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._deduplicate_urls(urls)` (sync, L395-L401) | 装饰器: `staticmethod` | 说明: -
- `GoofishReplicatePublisher._is_on_publish_page(self)` (async, L403-L410) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._dismiss_common_overlays(self)` (async, L412-L466) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._click_text_target(self, text)` (async, L468-L502) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._ensure_publish_page(self)` (async, L504-L539) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._fill_by_label_keywords(self, keywords, value, multiline=...)` (async, L541-L606) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._fill_by_selectors(self, selectors, value, multiline=...)` (async, L608-L689) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._fill_field(self, field_prefix, value, multiline=...)` (async, L691-L700) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._inspect_field(self, keywords)` (async, L702-L771) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._set_category_target(self, target_text)` (async, L773-L820) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._set_category_by_id(self, category_id)` (async, L822-L872) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._build_location_candidate(self, item_payload)` (sync, L874-L895) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._resolve_image_urls(self, item_payload)` (sync, L897-L913) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._resolve_title_description_price(self, item_payload)` (sync, L915-L940) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._download_images(self, image_urls, max_count=...)` (async, L942-L1019) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._upload_images(self, image_paths)` (async, L1021-L1060) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._upload_images._try_upload()` (async, L1034-L1046) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._take_screenshot(self)` (async, L1062-L1072) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._validate_publish_blockers(self, *, category_ok, location_filled)` (async, L1074-L1090) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher._click_publish_and_verify(self)` (async, L1092-L1115) | 装饰器: - | 说明: -
- `GoofishReplicatePublisher.replicate(self, item_payload, progress_callback=...)` (async, L1117-L1248) | 装饰器: - | 说明: 濠㈣泛绉撮崺銏ゅ矗閹存繄婵炵繝鑳堕埢濂告晬閸喐鏆滈柟?dry_run闁?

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
- 函数/方法数量: 79

### 类

- `AdaptiveStrategyManager` (L157-L439) | 基类: `-` | 方法数: 9 | 说明: 自适应策略管理器 - 基于多臂老虎机算法动态调整策略权重
- `SliderConcurrencyManager` (L448-L553) | 基类: `-` | 方法数: 8 | 说明: 滑块验证并发管理器
- `RetryStrategyStats` (L559-L652) | 基类: `-` | 方法数: 7 | 说明: 重试策略成功率统计管理器
- `XianyuSliderStealth` (L657-L6065) | 基类: `-` | 方法数: 42 | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame` (L4255-L4263) | 基类: `-` | 方法数: 6 | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame` (L4270-L4278) | 基类: `-` | 方法数: 6 | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame` (L4346-L4353) | 基类: `-` | 方法数: 6 | 说明: -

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
- `XianyuSliderStealth.simulate_slide(self, slider_button, trajectory)` (sync, L2275-L2627) | 装饰器: - | 说明: 模拟滑动 - 优化版本（增强随机性+智能学习）
- `XianyuSliderStealth._simulate_human_page_behavior(self)` (sync, L2629-L2632) | 装饰器: - | 说明: 模拟人类在验证页面的前置行为 - 极速模式已禁用
- `XianyuSliderStealth.find_slider_elements(self, fast_mode=...)` (sync, L2634-L3169) | 装饰器: - | 说明: 查找滑块元素（支持在主页面和所有frame中查找）
- `XianyuSliderStealth.is_scratch_captcha(self)` (sync, L3171-L3192) | 装饰器: - | 说明: 检测是否为刮刮乐类型验证码
- `XianyuSliderStealth.calculate_slide_distance(self, slider_button, slider_track)` (sync, L3194-L3282) | 装饰器: - | 说明: 计算滑动距离 - 增强精度，支持刮刮乐
- `XianyuSliderStealth.check_verification_success_fast(self, slider_button)` (sync, L3284-L3399) | 装饰器: - | 说明: 检查验证结果 - 极速模式
- `XianyuSliderStealth.check_verification_success_fast.check_container_status()` (sync, L3313-L3355) | 装饰器: - | 说明: 检查容器状态，返回(存在, 可见)
- `XianyuSliderStealth.check_page_changed(self)` (sync, L3401-L3426) | 装饰器: - | 说明: 检查页面是否改变
- `XianyuSliderStealth.check_verification_failure(self)` (sync, L3428-L3504) | 装饰器: - | 说明: 检查验证失败提示
- `XianyuSliderStealth._analyze_failure(self, attempt, slide_distance, trajectory_data)` (sync, L3506-L3527) | 装饰器: - | 说明: 分析失败原因并记录
- `XianyuSliderStealth.click_to_reset_slider(self)` (sync, L3529-L3599) | 装饰器: - | 说明: 点击失败提示区域以重置滑块
- `XianyuSliderStealth.solve_slider(self, max_retries=..., fast_mode=...)` (sync, L3601-L3812) | 装饰器: - | 说明: 处理滑块验证（极速模式 + 自适应策略）
- `XianyuSliderStealth._is_slider_present(self)` (sync, L3814-L3844) | 装饰器: - | 说明: 快速检测滑块是否仍在页面中（主页面 + frame）。
- `XianyuSliderStealth._wait_for_manual_slider(self, max_wait_seconds=..., check_interval=...)` (sync, L3846-L3877) | 装饰器: - | 说明: 手动模式：不自动拖动，等待用户在可视浏览器中完成滑块。
- `XianyuSliderStealth.close_browser(self)` (sync, L3879-L3936) | 装饰器: - | 说明: 安全关闭浏览器并清理资源
- `XianyuSliderStealth.__del__(self)` (sync, L3938-L3947) | 装饰器: - | 说明: 析构函数，确保资源释放（保险机制）
- `XianyuSliderStealth._check_login_success_by_element(self, page)` (sync, L3951-L3999) | 装饰器: - | 说明: 通过页面元素检测登录是否成功
- `XianyuSliderStealth._check_login_error(self, page)` (sync, L4001-L4052) | 装饰器: - | 说明: 检测登录是否出现错误（如账密错误）
- `XianyuSliderStealth._detect_verification_type(self, frame)` (sync, L4054-L4120) | 装饰器: - | 说明: 检测 iframe 内的具体验证类型
- `XianyuSliderStealth._detect_qr_code_verification(self, page)` (sync, L4122-L4482) | 装饰器: - | 说明: 检测是否存在二维码/人脸验证（排除滑块验证）
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__init__(self, original_frame, verify_type, verify_url=..., screenshot_path=...)` (sync, L4256-L4260) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__getattr__(self, name)` (sync, L4262-L4263) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__init__(self, original_frame, verify_type, verify_url=..., screenshot_path=...)` (sync, L4271-L4275) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__getattr__(self, name)` (sync, L4277-L4278) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__init__(self, original_frame, verify_url, screenshot_path=...)` (sync, L4347-L4350) | 装饰器: - | 说明: -
- `XianyuSliderStealth._detect_qr_code_verification.VerificationFrame.__getattr__(self, name)` (sync, L4352-L4353) | 装饰器: - | 说明: -
- `XianyuSliderStealth._get_face_verification_url(self, frame)` (sync, L4484-L4602) | 装饰器: - | 说明: 在alibaba-login-box frame中，点击'其他验证方式'，然后找到'通过拍摄脸部'的验证按钮，获取链接
- `XianyuSliderStealth.login_with_password_playwright(self, account, password, show_browser=..., slider_mode=..., notification_callback=...)` (sync, L4604-L5586) | 装饰器: - | 说明: 使用Playwright进行密码登录（新方法，替代DrissionPage）
- `XianyuSliderStealth.login_with_password_playwright.run_async_callback()` (sync, L5346-L5359) | 装饰器: - | 说明: -
- `XianyuSliderStealth.login_with_password_headful(self, account=..., password=..., show_browser=...)` (sync, L5588-L5955) | 装饰器: - | 说明: 通过浏览器进行密码登录并获取Cookie (使用DrissionPage)
- `XianyuSliderStealth.run(self, url)` (sync, L5957-L6035) | 装饰器: - | 说明: 运行主流程，返回(成功状态, cookie数据)
- `XianyuSliderStealth.async_run(self, url)` (async, L6037-L6060) | 装饰器: - | 说明: 异步运行主流程，返回(成功状态, cookie数据)
- `XianyuSliderStealth.async_run._run_in_thread()` (sync, L6044-L6057) | 装饰器: - | 说明: 在独立线程中运行同步代码
- `XianyuSliderStealth._async_close_browser(self)` (async, L6062-L6065) | 装饰器: - | 说明: 异步版本的清理方法（兼容性保留，实际清理由同步 run 方法完成）
- `get_slider_stats()` (sync, L6067-L6069) | 装饰器: - | 说明: 获取滑块验证并发统计信息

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

