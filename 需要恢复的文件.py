    def draw_profile_directly(self, doc, model, profile_data):
        """
        直接使用AutoCAD COM API绘制剖面图，根据模板规范
        
        Args:
            doc: AutoCAD文档对象
            model: AutoCAD模型空间对象
            profile_data: 剖面线数据
        """
        import win32com.client
        import pythoncom
        import math
        import logging
        
        # 检查model对象是否有效
        if not model:
            logger.error("draw_profile_directly: model对象为None，无法绘制剖面图")
            return
        
        # 在绘制前设置CAD图层和文字样式
        logging.info("开始设置CAD图层和文字样式...")
        self.set_cad_layers(doc)
        self.set_cad_text_styles(doc)
        logging.info("CAD图层和文字样式设置完成")
        
        # 获取剖面数据
        profile_line = profile_data.get('profile_line', {})
        drilling_points = profile_line.get('drilling_points', [])
        profile_code = profile_line.get('profile_code', '')
        point_spacings = profile_line.get('point_spacings', [])  # 勘探点间距
        
        if not drilling_points:
            # 当没有钻孔点时，显示提示信息
            try:
                text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [10/1000, 200/1000, 0])
                # 使用基础文字高度，根据比例尺调整
                default_text_height = 0.01 * (1000.0 / vertical_scale)  # 基础10mm，根据垂直比例尺调整
                model.AddText("没有找到钻孔点数据", text_pt, default_text_height)
            except Exception as e:
                logger.error(f"绘制无钻孔点提示信息失败: {str(e)}")
            return
        
        # 转换单位（1cm=0.01米）
        def cm_to_m(cm):
            return cm / 100
        
        def m_to_cm(m):
            return m * 100
        
        # 图层映射
        layer_map = {
            'frame': 'Geotech_TuKuang',           # 图框
            'profile': 'Geotech_PouMian',         # 剖面主体
            'drill_hole': 'Geotech_ZuanKong',     # 钻孔
            'stratum': 'Geotech_PouMian',         # 地层
            'ruler': 'Geotech_ZhuZhiBiaoChi',     # 立柱标尺
            'text': 'Geotech_WenZi',              # 文字
            'hatch': 'Geotech_TianChong',         # 填充
            'north_arrow': 'Geotech_BeiJiaoZhiShi',# 北角指示
            'boundary': 'Geotech_BianJieXian',     # 边界线
            'ground_line': 'Geotech_DiMianXian'    # 地面线
        }
        
        # 文字样式映射
        text_style_map = {
            'title': '标题',                       # 标题
            'profile_code': '标题',                 # 剖面编号
            'drill_code': '孔口标注',              # 钻孔编号
            'elevation': '孔口标注',              # 高程标注
            'legend': '图例',                     # 说明文字
            'note': '标注栏-第一列',              # 备注
            'depth': '层底深度',                  # 层底深度
            'stratum': '土层名称',                 # 地层编号+名称
            'scale': '标注栏-第一列'              # 比例尺标注
        }
        
        # 水平偏移量，用于文本定位
        horizontal_offset = 0.01  # 1cm偏移量
        
        # 设置当前图层和文字样式的辅助函数
        def set_layer_and_style(entity, layer_name, text_style=None):
            """
            设置实体的图层和文字样式
            
            Args:
                entity: AutoCAD实体对象
                layer_name: 图层名称
                text_style: 文字样式名称（仅对文字对象有效）
            """
            if entity:
                # 设置图层
                try:
                    entity.Layer = layer_name
                except Exception as e:
                    logging.warning(f"设置实体图层为 {layer_name} 失败: {str(e)}")
                
                # 设置文字样式（仅对文字对象有效）
                if text_style and hasattr(entity, 'StyleName'):
                    try:
                        entity.StyleName = text_style
                    except Exception as e:
                        logging.warning(f"设置文字样式为 {text_style} 失败: {str(e)}")
                
                # 应用用户设置的文字样式属性
                if text_style and hasattr(entity, 'StyleName'):
                    # 从文字样式设置中获取当前样式的设置
                    style_settings = self.text_styles_settings.get(text_style, {})
                    
                    # 设置文字高度
                    if hasattr(entity, 'Height'):
                        try:
                            # 使用用户设置的高度，否则使用默认text_height
                            height = style_settings.get("Height", text_height)
                            entity.Height = height
                        except Exception as e:
                            logging.warning(f"设置文字高度失败: {str(e)}")
                    
                    # 设置文字宽度比例
                    if hasattr(entity, 'WidthScale'):
                        try:
                            width_scale = style_settings.get("WidthScale")
                            if width_scale is not None:
                                entity.WidthScale = width_scale
                        except Exception as e:
                            logging.warning(f"设置文字宽度比例失败: {str(e)}")
                    
                    # 设置文字倾斜角度
                    if hasattr(entity, 'ObliqueAngle'):
                        try:
                            oblique_angle = style_settings.get("ObliqueAngle")
                            if oblique_angle is not None:
                                entity.ObliqueAngle = oblique_angle
                        except Exception as e:
                            logging.warning(f"设置文字倾斜角度失败: {str(e)}")
                    
                    # 设置文字颜色
                    if hasattr(entity, 'Color'):
                        try:
                            color = style_settings.get("Color")
                            if color is not None:
                                entity.Color = color
                        except Exception as e:
                            logging.warning(f"设置文字颜色失败: {str(e)}")
        
        # 1. 计算高程范围
        # 获取所有钻孔的孔口高程
        all_elevations = [point.get('elevation', 0.0) for point in drilling_points]
        # 获取所有地层的底部高程
        all_strata_bottoms = []
        for point in drilling_points:
            strata = point.get('strata_data', [])
            for stratum in strata:
                all_strata_bottoms.append(stratum.get('bottom_elevation', 0.0))
        
        # 计算最大和最小高程
        max_elevation = max(all_elevations) + 5.0  # 最大高程加5米
        min_elevation = min(all_strata_bottoms) - 5.0  # 最小高程减5米
        elevation_range = max_elevation - min_elevation
        
        # 2. 比例尺设置
        # 从profile_data获取比例尺，否则使用默认值
        horizontal_scale = profile_line.get('horizontal_scale', 500.0)  # 1:500
        vertical_scale = profile_line.get('vertical_scale', 100.0)  # 1:100
        
        # 解析比例尺，如果是字符串格式（如"1:500"或"1 : 500"）
        def parse_scale(scale_value):
            if isinstance(scale_value, str):
                # 处理各种格式："1:500", "1 : 500", "500"
                scale_value = scale_value.strip()
                if ':' in scale_value:
                    # 从"1:500"或"1 : 500"中提取数值
                    scale_value = scale_value.split(':')[1].strip()
                return float(scale_value)
            return float(scale_value)
        
        # 确保比例尺是数值类型，避免字符串除法错误
        try:
            horizontal_scale = parse_scale(horizontal_scale)
            vertical_scale = parse_scale(vertical_scale)
        except (ValueError, TypeError) as e:
            logger.error(f"比例尺转换为数值类型失败: {str(e)}")
            # 使用默认值
            horizontal_scale = 500.0
            vertical_scale = 100.0
        
        logger.info(f"使用的比例尺：水平={horizontal_scale}，垂直={vertical_scale}")
        
        # 根据比例尺计算比例尺因子
        # 公式：CAD单位 = 实际长度（米） * 比例尺因子
        # 对于1:200比例尺，实际1米 = CAD中5个单位（7.6米 = 7.6 * 5 = 38单位）
        # 比例尺因子 = 1000 / 比例尺 （因为1米=1000毫米，比例尺是毫米:毫米）
        horizontal_scale_factor = 1000.0 / horizontal_scale  # 单位/米
        vertical_scale_factor = 1000.0 / vertical_scale  # 单位/米
        
        logger.info(f"使用的比例尺因子：水平={horizontal_scale_factor} 单位/米，垂直={vertical_scale_factor} 单位/米")
        
        # 3. 计算钻孔位置
        drill_positions = []  # 存储钻孔位置和数据
        all_strata_lines = []  # 存储所有地层线数据
        
        # 设置绘图参数（米），根据水平比例尺调整
        # 基础边距（cm）
        base_left_margin = 3.0  # 左侧边距3.0cm
        base_right_margin = 2.0  # 右侧边距2.0cm
        base_top_margin = 3.0  # 上侧边距3.0cm
        base_bottom_margin = 2.5  # 下侧边距2.5cm
        
        # 根据水平比例尺调整边距（cm_to_m将cm转换为米，乘以水平比例尺因子调整实际显示大小）
        scale_factor = horizontal_scale_factor / 0.01  # 0.01是1cm=0.01米的转换因子
        left_margin = cm_to_m(base_left_margin) * scale_factor  # 左侧边距
        right_margin = cm_to_m(base_right_margin) * scale_factor  # 右侧边距
        top_margin = cm_to_m(base_top_margin) * scale_factor  # 上侧边距
        bottom_margin = cm_to_m(base_bottom_margin) * scale_factor  # 下侧边距
        
        # 钻孔起始位置
        drill_start_x = left_margin + cm_to_m(1.5) * scale_factor  # 最左侧钻孔左面1.5cm处是标尺
        
        # 计算每个钻孔的x位置（考虑实际间距）
        current_x = drill_start_x
        
        # 保存钻孔x位置，用于计算图框大小
        temp_drill_x = []
        
        for i, point in enumerate(drilling_points):
            # 获取钻孔数据
            point_code = point.get('point_code', '')
            elevation = point.get('elevation', 0.0)  # 孔口高程（地面线）
            final_depth = point.get('final_depth', 0.0)
            bottom_elevation = elevation - final_depth  # 孔底高程
            
            # 计算Y坐标
            # 孔口Y坐标（地面线）
            # 修改Y坐标计算逻辑，确保高程越高位置越靠上
            top_y = top_margin + (elevation - min_elevation) * vertical_scale_factor
            # 孔底Y坐标
            bottom_y = top_margin + (bottom_elevation - min_elevation) * vertical_scale_factor
            
            # 保存钻孔x位置，用于计算图框大小
            temp_drill_x.append(current_x)
            
            # 保存钻孔位置和数据
            drill_positions.append({
                'x': current_x,
                'code': point_code,
                'elevation': elevation,
                'final_depth': final_depth,
                'bottom_elevation': bottom_elevation,
                'top_y': top_y,
                'bottom_y': bottom_y
            })
            
            # 处理地层数据
            strata = point.get('strata_data', [])
            point_strata = []
            
            for stratum in strata:
                top_depth = stratum.get('top_depth', 0.0)  # 层顶埋深
                bottom_depth = stratum.get('bottom_depth', 0.0)  # 层底埋深
                
                # 计算层顶和层底高程
                top_elev = elevation - top_depth
                bottom_elev = elevation - bottom_depth
                
                # 计算Y坐标
                # 修改Y坐标计算逻辑，确保高程越高位置越靠上
                stratum_top_y = top_margin + (top_elev - min_elevation) * vertical_scale_factor
                stratum_bottom_y = top_margin + (bottom_elev - min_elevation) * vertical_scale_factor
                
                # 保存地层数据
                point_strata.append({
                    'top_depth': top_depth,
                    'bottom_depth': bottom_depth,
                    'top_elevation': top_elev,
                    'bottom_elevation': bottom_elev,
                    'top_y': stratum_top_y,
                    'bottom_y': stratum_bottom_y,
                    'name': stratum.get('stratum_name', ''),
                    'code': stratum.get('stratum_code', '')
                })
            
            all_strata_lines.append(point_strata)
            
            # 计算下一个钻孔的x位置（考虑勘探点间距）
            if i < len(drilling_points) - 1 and i < len(point_spacings):
                # 使用实际勘探点间距乘以水平比例尺
                actual_spacing = point_spacings[i]  # 实际间距（米）
                cad_spacing = actual_spacing * horizontal_scale_factor  # CAD单位（米）
                current_x += cad_spacing
            else:
                # 默认间距，根据比例尺调整
                current_x += cm_to_m(4.0) * scale_factor
        
        # 4. 计算图框大小
        # 计算钻孔分布的总长度（CAD单位）
        if temp_drill_x:
            min_x = min(temp_drill_x)
            max_x = max(temp_drill_x)
            cad_length = max_x - min_x
            # 添加两侧延伸（各1cm），根据比例尺调整
            cad_length += 2 * cm_to_m(1.0) * scale_factor
            # 转换为实际长度（米）
            actual_length = cad_length / horizontal_scale_factor
        else:
            actual_length = 50.0  # 默认50米
        
        # 根据用户要求，使用固定比例尺因子计算图框大小
        # 用户要求：1:100的比例尺，实际1米 = CAD中0.1个单位
        
        # 计算绘图区域大小（CAD单位）
        # 实际长度（米） * 比例尺因子 = CAD长度（单位）
        draw_width = actual_length * horizontal_scale_factor  # CAD单位
        draw_height = elevation_range * vertical_scale_factor  # CAD单位
        
        # 根据用户要求，增加图框尺寸，使其比剖面高宽大些
        margin_ratio = 1/2  # 50%，增加边距比例
        draw_width *= (1 + margin_ratio)
        draw_height *= (1 + margin_ratio)
        
        # 计算图框总大小（CAD单位）
        width = draw_width + left_margin + right_margin
        height = draw_height + top_margin + bottom_margin
        
        # 增加最小图框尺寸，确保图框足够大
        min_width = 600.0 / 1000  # 600mm = 0.6m
        min_height = 400.0 / 1000  # 400mm = 0.4m
        max_width = 1500.0 / 1000  # 1500mm = 1.5m
        max_height = 1000.0 / 1000  # 1000mm = 1.0m
        
        width = max(min_width, min(max_width, width))
        height = max(min_height, min(max_height, height))
        
        logger.info(f"计算的图框大小：宽={width*1000}mm，高={height*1000}mm")
        
        # 5. 绘制完整图框
        # 绘制外框
        outer_pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, 0, 0])
        outer_pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width, 0, 0])
        outer_pt3 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width, height, 0])
        outer_pt4 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0, height, 0])
        
        line = model.AddLine(outer_pt1, outer_pt2)
        set_layer_and_style(line, layer_map['frame'])
        line = model.AddLine(outer_pt2, outer_pt3)
        set_layer_and_style(line, layer_map['frame'])
        line = model.AddLine(outer_pt3, outer_pt4)
        set_layer_and_style(line, layer_map['frame'])
        line = model.AddLine(outer_pt4, outer_pt1)
        set_layer_and_style(line, layer_map['frame'])
        
        # 绘制内框，与外框间距3mm，根据比例尺调整
        base_margin_3mm = 0.3  # 3mm = 0.3cm
        margin_3mm = cm_to_m(base_margin_3mm) * scale_factor  # 根据比例尺调整3mm间距
        inner_pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [margin_3mm, margin_3mm, 0])
        inner_pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width - margin_3mm, margin_3mm, 0])
        inner_pt3 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width - margin_3mm, height - margin_3mm, 0])
        inner_pt4 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [margin_3mm, height - margin_3mm, 0])
        
        # 绘制内框的四条边
        # 使用数值设置线宽，避免使用可能不可用的常量
        line1 = model.AddLine(inner_pt1, inner_pt2)
        set_layer_and_style(line1, layer_map['frame'])
        try:
            line1.LineWeight = 0.1  # 1mm = 0.1单位
        except Exception as e:
            logger.warning(f"设置线宽失败: {str(e)}")
        
        line2 = model.AddLine(inner_pt2, inner_pt3)
        set_layer_and_style(line2, layer_map['frame'])
        try:
            line2.LineWeight = 0.1  # 1mm = 0.1单位
        except Exception as e:
            logger.warning(f"设置线宽失败: {str(e)}")
        
        line3 = model.AddLine(inner_pt3, inner_pt4)
        set_layer_and_style(line3, layer_map['frame'])
        try:
            line3.LineWeight = 0.1  # 1mm = 0.1单位
        except Exception as e:
            logger.warning(f"设置线宽失败: {str(e)}")
        
        line4 = model.AddLine(inner_pt4, inner_pt1)
        set_layer_and_style(line4, layer_map['frame'])
        try:
            line4.LineWeight = 0.1  # 1mm = 0.1单位
        except Exception as e:
            logger.warning(f"设置线宽失败: {str(e)}")
        
        # 6. 绘制立柱标尺
        # 标尺位置：最左侧钻孔左面2.5cm处，根据比例尺调整
        base_ruler_offset = 2.5  # 2.5cm
        ruler_x = drill_positions[0]['x'] - cm_to_m(base_ruler_offset) * scale_factor
        base_ruler_width = 0.9  # 标尺宽度9mm
        ruler_width = cm_to_m(base_ruler_width) * scale_factor  # 标尺宽度
        
        # 标尺高度设置比剖面高度上下延长4米
        extended_min_elevation = min_elevation - 4.0
        extended_max_elevation = max_elevation + 4.0
        
        # 计算延长后的标尺顶部和底部Y坐标
        ruler_top_y = top_margin + (extended_min_elevation - min_elevation) * vertical_scale_factor
        ruler_bottom_y = top_margin + (extended_max_elevation - min_elevation) * vertical_scale_factor
        
        # 绘制标尺外框
        # 使用AddLine方法绘制矩形，避免AddRectangle参数问题
        left_x = ruler_x
        bottom_y = min(ruler_top_y, ruler_bottom_y)
        top_y = max(ruler_top_y, ruler_bottom_y)
        right_x = ruler_x + ruler_width
        
        # 绘制矩形的四条边
        # 上边界
        pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, top_y, 0])
        pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, top_y, 0])
        line = model.AddLine(pt1, pt2)
        set_layer_and_style(line, layer_map['ruler'])
        # 右边界
        pt3 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, bottom_y, 0])
        line = model.AddLine(pt2, pt3)
        set_layer_and_style(line, layer_map['ruler'])
        # 下边界
        pt4 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, bottom_y, 0])
        line = model.AddLine(pt3, pt4)
        set_layer_and_style(line, layer_map['ruler'])
        # 左边界
        line = model.AddLine(pt4, pt1)
        set_layer_and_style(line, layer_map['ruler'])
        
        # 绘制标尺刻度和填充（黑色填充1米，间隔1米再填充）
        # 基础文字高度10mm，根据比例尺调整
        # 字体大小调整，确保在不同比例尺下显示清晰
        # 在CAD中，文字高度通常以毫米为单位，10-20mm比较合适
        # 基础文字高度10mm = 0.01米
        base_text_height = 0.01  # 基础文字高度10mm
        # 字体大小随比例尺变化，确保不同比例尺下显示一致
        # 比例尺越大（分母越小），文字应该越大
        text_height = base_text_height * (1000.0 / vertical_scale)  # 根据垂直比例尺调整字体大小
        
        # 每米绘制一条刻度线和填充
        for elev in range(int(math.ceil(extended_min_elevation)), int(math.floor(extended_max_elevation)) + 1, 1):
            # 计算刻度Y坐标
            # 修改Y坐标计算逻辑，确保高程越高位置越靠上
            tick_y = top_margin + (elev - min_elevation) * vertical_scale_factor
            
            # 绘制刻度线
            tick_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x, tick_y, 0])
            tick_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x + ruler_width, tick_y, 0])
            line = model.AddLine(tick_start, tick_end)
            set_layer_and_style(line, layer_map['ruler'])
            
            # 黑色填充1米，间隔1米再填充
            if elev % 2 == 0:
                # 填充区域
                # 修改Y坐标计算逻辑，确保高程越高位置越靠上
                fill_top_y = tick_y  # 高高程对应的Y坐标
                fill_bottom_y = top_margin + ((elev + 1) - min_elevation) * vertical_scale_factor  # 低高程对应的Y坐标
                
                # 确保填充区域有效
                left_x = ruler_x
                right_x = ruler_x + ruler_width
                bottom_y = min(fill_top_y, fill_bottom_y)
                top_y = max(fill_top_y, fill_bottom_y)
                
                # 计算宽度和高度（必须为正数）
                width = right_x - left_x
                height = top_y - bottom_y
                
                if width > 0 and height > 0:
                    # 使用AddLine方法绘制填充矩形
                    # 上边界
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, top_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, top_y, 0])
                    line = model.AddLine(pt1, pt2)
                    set_layer_and_style(line, layer_map['ruler'])
                    # 右边界
                    pt3 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [right_x, bottom_y, 0])
                    line = model.AddLine(pt2, pt3)
                    set_layer_and_style(line, layer_map['ruler'])
                    # 下边界
                    pt4 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [left_x, bottom_y, 0])
                    line = model.AddLine(pt3, pt4)
                    set_layer_and_style(line, layer_map['ruler'])
                    # 左边界
                    line = model.AddLine(pt4, pt1)
                    set_layer_and_style(line, layer_map['ruler'])
                    
                    # 填充颜色 - 使用AutoCAD的Hatch对象
                    try:
                        # 创建多段线作为边界
                        # 多段线的顶点数组
                        vertices = [
                            left_x, top_y, 0,
                            right_x, top_y, 0,
                            right_x, bottom_y, 0,
                            left_x, bottom_y, 0,
                            left_x, top_y, 0
                        ]
                        
                        # 转换为VT_ARRAY | VT_R8类型
                        polyline_vertices = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vertices)
                        
                        # 创建多段线
                        polyline = model.AddPolyline(polyline_vertices)
                        
                        # 使用Hatch对象填充
                        hatch = model.AddHatch(0, "SOLID", True)
                        set_layer_and_style(hatch, layer_map['hatch'])
                        
                        # 添加边界（使用多段线的ObjectID数组）
                        hatch.AppendOuterLoop([polyline.ObjectID])
                        
                        # 计算填充
                        hatch.Evaluate()
                        
                        # 删除临时多段线
                        polyline.Delete()
                    except Exception as e:
                        logger.warning(f"填充矩形失败，使用简单线条绘制: {str(e)}")
        
        # 立柱标尺左侧高程标注，与立柱标尺保持0.5cm距离
        text_offset = cm_to_m(0.5) * scale_factor  # 0.5cm距离
        
        # 在立柱标尺顶部添加"高程（m）"
        elevation_text = "高程（m）"
        elevation_text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x - text_offset, ruler_top_y, 0])
        text = model.AddText(elevation_text, elevation_text_pt, text_height)
        set_layer_and_style(text, layer_map['text'], text_style_map['elevation'])
        
        # 在标尺左侧绘制高程数值（每2米）
        for elev in range(int(math.ceil(extended_min_elevation)), int(math.floor(extended_max_elevation)) + 1, 2):
            # 计算Y坐标
            # 修改Y坐标计算逻辑，确保高程越高位置越靠上
            text_y = top_margin + (elev - min_elevation) * vertical_scale_factor
            
            # 绘制高程值（取整）
            text_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [ruler_x - text_offset, text_y, 0])
            text = model.AddText(f'{round(elev)}', text_pt, text_height)
            set_layer_and_style(text, layer_map['text'], text_style_map['elevation'])
            text.Alignment = 2  # 右对齐
        
        # 6. 绘制钻孔
        for drill in drill_positions:
            x = drill['x']
            top_y = drill['top_y']
            bottom_y = drill['bottom_y']
            point_code = drill['code']
            elevation = drill['elevation']
            final_depth = drill['final_depth']
            
            # 绘制钻孔竖线
            pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, top_y, 0])
            pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, bottom_y, 0])
            drill_line = model.AddLine(pt1, pt2)
            set_layer_and_style(drill_line, layer_map['drill_hole'])
            try:
                drill_line.LineWeight = 0.1  # 1mm = 0.1单位
            except Exception as e:
                logger.warning(f"设置钻孔线宽失败: {str(e)}")
            
            # 绘制孔口高程（地面线）
            # 水平偏移量根据水平比例尺调整
            ground_line_offset = cm_to_m(0.5) * (horizontal_scale_factor / 0.01)
            ground_line_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x - ground_line_offset, top_y, 0])
            ground_line_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x + ground_line_offset, top_y, 0])
            ground_line = model.AddLine(ground_line_start, ground_line_end)
            set_layer_and_style(ground_line, layer_map['ground_line'])
            
            # 绘制钻孔编号（优化位置：钻孔正上方，居中显示）
            code_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, top_y + text_height, 0])
            code_text = model.AddText(point_code, code_pt, text_height)
            set_layer_and_style(code_text, layer_map['text'], text_style_map['drill_code'])
            # 确保WidthScale为1.0，避免文字变宽（布满）
            if hasattr(code_text, 'WidthScale'):
                code_text.WidthScale = 1.0
            
            # 绘制孔口高程值（优化位置：钻孔顶部右侧，水平对齐）
            elev_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x + horizontal_offset, top_y, 0])
            elev_text = model.AddText(f'{elevation:.2f}', elev_pt, text_height)
            set_layer_and_style(elev_text, layer_map['text'], text_style_map['drill_code'])
            
            # 在钻孔底部绘制钻孔深度数值（优化位置：钻孔底部右侧，水平对齐）
            drill_depth_x = x + horizontal_offset
            drill_depth_y = bottom_y - text_height / 2  # 垂直居中
            
            # 绘制钻孔深度数值，小数点后两位有效
            drill_depth_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill_depth_x, drill_depth_y, 0])
            depth_text = model.AddText(f'{final_depth:.2f}', drill_depth_pt, text_height)
            set_layer_and_style(depth_text, layer_map['text'], text_style_map['depth'])
        
        # 7. 绘制地层线
        # 定义地层类型到颜色的映射（使用数值表示颜色）
        stratum_color_map = {
            "素填土": 2,  # 黄色
            "粉质黏土": 1,  # 红色
            "黏土": 6,  # 洋红色
            "粉土": 4,  # 青色
            "粉砂": 5,  # 蓝色
            "细砂": 3,  # 绿色
            "中砂": 140,  # 灰色
            "粗砂": 100,  # 深灰色
            "砾砂": 50,  # 暗灰色
            "圆砾": 80,  # 青灰色
            "卵石": 60,  # 蓝灰色
            "基岩": 200  # 浅灰色
        }
        
        for i in range(len(drilling_points)):
            drill = drill_positions[i]
            x = drill['x']
            strata = all_strata_lines[i]
            
            for stratum in strata:
                # 绘制单个钻孔的地层线
                stratum_top_y = stratum['top_y']
                stratum_bottom_y = stratum['bottom_y']
                stratum_name = stratum.get('name', '')
                
                # 设置地层线颜色
                # 使用0表示ByLayer（当前图层颜色）
                color = stratum_color_map.get(stratum_name, 0)  # 默认使用当前图层颜色
                # 绘制单个钻孔的地层线
                pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, stratum_top_y, 0])
                pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, stratum_bottom_y, 0])
                stratum_line = model.AddLine(pt1, pt2)
                stratum_line.Color = color
                set_layer_and_style(stratum_line, layer_map['stratum'])
                
                # 最左侧钻孔的地层线向左水平延伸1cm
                if i == 0:
                    # 向左延伸1cm
                    extend_left_x = x - cm_to_m(1.0)
                    # 延伸层顶线
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, stratum_top_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_left_x, stratum_top_y, 0])
                    extend_line1 = model.AddLine(pt1, pt2)
                    extend_line1.Color = color
                    set_layer_and_style(extend_line1, layer_map['stratum'])
                    # 延伸层底线
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, stratum_bottom_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_left_x, stratum_bottom_y, 0])
                    extend_line2 = model.AddLine(pt1, pt2)
                    extend_line2.Color = color
                    set_layer_and_style(extend_line2, layer_map['stratum'])
                    # 连接延伸线的两端，形成封闭的延伸区域
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_left_x, stratum_top_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_left_x, stratum_bottom_y, 0])
                    extend_line3 = model.AddLine(pt1, pt2)
                    extend_line3.Color = color
                    set_layer_and_style(extend_line3, layer_map['stratum'])
                
                # 最右侧钻孔的地层线向右水平延伸1cm
                if i == len(drilling_points) - 1:
                    # 向右延伸1cm
                    extend_right_x = x + cm_to_m(1.0)
                    # 延伸层顶线
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, stratum_top_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_right_x, stratum_top_y, 0])
                    extend_line1 = model.AddLine(pt1, pt2)
                    extend_line1.Color = color
                    set_layer_and_style(extend_line1, layer_map['stratum'])
                    # 延伸层底线
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, stratum_bottom_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_right_x, stratum_bottom_y, 0])
                    extend_line2 = model.AddLine(pt1, pt2)
                    extend_line2.Color = color
                    set_layer_and_style(extend_line2, layer_map['stratum'])
                    # 连接延伸线的两端，形成封闭的延伸区域
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_right_x, stratum_top_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [extend_right_x, stratum_bottom_y, 0])
                    extend_line3 = model.AddLine(pt1, pt2)
                    extend_line3.Color = color
                    set_layer_and_style(extend_line3, layer_map['stratum'])
                
                # 在钻孔右侧，地层线与钻孔交汇处绘制层底深度（层底高程）
                # 计算显示位置：钻孔右侧，地层底部y坐标处
                text_offset_x = cm_to_m(0.2)  # 右侧偏移0.2cm
                text_x = x + text_offset_x
                text_y = stratum_bottom_y - text_height / 2  # 垂直居中
                
                # 计算层底深度：孔口高程 - 层底高程
                bottom_depth = drill['elevation'] - stratum['bottom_elevation']
                
                # 绘制层底深度，小数点后两位有效
                depth_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [text_x, text_y, 0])
                text = model.AddText(f'{bottom_depth:.2f}', depth_pt, text_height)
                set_layer_and_style(text, layer_map['text'], text_style_map['depth'])
                
                # 在层底深度和层顶深度中间绘制地层编号+地层名称
                # 计算显示位置：钻孔右侧，地层中间y坐标处
                mid_y = (stratum_top_y + stratum_bottom_y) / 2  # 层顶和层底中间
                stratum_text_offset_x = cm_to_m(0.2)  # 右侧偏移0.2cm
                stratum_text_x = x + stratum_text_offset_x
                stratum_text_y = mid_y  # 垂直居中
                
                # 绘制地层编号+地层名称
                stratum_text = f'{stratum["code"]} {stratum["name"]}'
                stratum_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [stratum_text_x, stratum_text_y, 0])
                text = model.AddText(stratum_text, stratum_pt, text_height)
                set_layer_and_style(text, layer_map['text'], text_style_map['stratum'])
        
        # 8. 连接相邻钻孔的地层线
        # 定义地层特征分类函数
        def classify_stratum(stratum, drill_count):
            """
            自动识别地层类型（主要地层 / 缺层 / 透镜体 / 夹层）
            
            Args:
                stratum: 地层数据
                drill_count: 钻遇钻孔数
                
            Returns:
                str: 地层类型
            """
            # 计算地层厚度
            thickness = stratum.get('bottom_depth', 0) - stratum.get('top_depth', 0)
            
            # 主要地层：厚度≥1m、钻遇钻孔数≥3个
            if thickness >= 1.0 and drill_count >= 3:
                return "main_stratum"
            # 夹层：厚度 < 1m
            elif thickness < 1.0:
                return "interlayer"
            # 透镜体：厚度变化率大、钻遇钻孔数≤3个
            elif drill_count <= 3:
                return "lens"
            # 缺层：其他情况
            else:
                return "missing"
        
        # 统计各地层的钻遇钻孔数
        stratum_drill_count = {}
        for strata in all_strata_lines:
            for stratum in strata:
                code = stratum['code']
                if code not in stratum_drill_count:
                    stratum_drill_count[code] = 0
                stratum_drill_count[code] += 1
        
        # 连接相邻钻孔的地层线
        for i in range(len(drilling_points) - 1):
            current_drill = drill_positions[i]
            next_drill = drill_positions[i+1]
            current_strata = all_strata_lines[i]
            next_strata = all_strata_lines[i+1]
            
            # 创建地层编号到地层数据的映射
            current_strata_map = {stratum['code']: stratum for stratum in current_strata}
            next_strata_map = {stratum['code']: stratum for stratum in next_strata}
            
            # 获取所有唯一的地层编号
            all_stratum_codes = set(current_strata_map.keys()) | set(next_strata_map.keys())
            
            # 遍历所有地层编号，连接相同编号的地层线
            for code in all_stratum_codes:
                # 获取当前地层和下一个地层的信息
                current_stratum = current_strata_map.get(code)
                next_stratum = next_strata_map.get(code)
                
                # 获取地层类型
                drill_count = stratum_drill_count.get(code, 0)
                stratum_type = classify_stratum(current_stratum, drill_count) if current_stratum else "missing"
                
                # 场景1：两侧都有该地层
                if current_stratum and next_stratum:
                    stratum_name = current_stratum.get('name', '')
                    
                    # 设置地层线颜色
                    # 使用0表示ByLayer（当前图层颜色）
                    color = stratum_color_map.get(stratum_name, 0)  # 默认使用当前图层颜色
                    
                    # 连接对应地层的顶部
                    current_top_y = current_stratum['top_y']
                    next_top_y = next_stratum['top_y']
                    
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_drill['x'], current_top_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [next_drill['x'], next_top_y, 0])
                    top_line = model.AddLine(pt1, pt2)
                    top_line.Color = color
                    set_layer_and_style(top_line, layer_map['stratum'])
                    
                    # 连接对应地层的底部
                    current_bottom_y = current_stratum['bottom_y']
                    next_bottom_y = next_stratum['bottom_y']
                    
                    pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_drill['x'], current_bottom_y, 0])
                    pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [next_drill['x'], next_bottom_y, 0])
                    bottom_line = model.AddLine(pt1, pt2)
                    bottom_line.Color = color
                    set_layer_and_style(bottom_line, layer_map['stratum'])
                    
                    # 在两孔中间绘制地层编号+地层名称
                    # 计算两孔中间位置
                    mid_x = (current_drill['x'] + next_drill['x']) / 2
                    
                    # 计算地层中间y坐标
                    current_mid_y = (current_stratum['top_y'] + current_stratum['bottom_y']) / 2
                    next_mid_y = (next_stratum['top_y'] + next_stratum['bottom_y']) / 2
                    mid_y = (current_mid_y + next_mid_y) / 2
                    
                    # 绘制地层编号+地层名称
                    stratum_text = f'{current_stratum["code"]} {current_stratum["name"]}'
                    stratum_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, mid_y, 0])
                    text = model.AddText(stratum_text, stratum_pt, text_height)
                    set_layer_and_style(text, layer_map['text'], text_style_map['stratum'])
                
                # 场景2：当前钻孔有该地层，下一个钻孔没有（左孔有，右孔无 - 上尖灭）
                elif current_stratum and not next_stratum:
                    stratum_name = current_stratum.get('name', '')
                    color = stratum_color_map.get(stratum_name, 0)  # 默认使用当前图层颜色
                    
                    # 上尖灭：顶部逐渐收窄，与上覆地层融合
                    # 查找当前地层在当前钻孔中的索引
                    current_stratum_index = -1
                    for j, s in enumerate(current_strata):
                        if s['code'] == code:
                            current_stratum_index = j
                            break
                    
                    # 上覆地层
                    overlying_stratum = current_strata[current_stratum_index - 1] if current_stratum_index > 0 else None
                    
                    # 绘制上尖灭
                    if overlying_stratum:
                        # 连接当前地层顶部到上覆地层底部
                        pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_drill['x'], current_stratum['top_y'], 0])
                        # 计算尖灭点：当前地层和上覆地层的交点
                        # 假设尖灭在两个钻孔中间位置
                        mid_x = (current_drill['x'] + next_drill['x']) / 2
                        # 顶部尖灭点：上覆地层底部和当前地层顶部的交点
                        top_pinching_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, overlying_stratum['bottom_y'], 0])
                        
                        # 绘制顶部尖灭线
                        top_line = model.AddLine(pt1, top_pinching_pt)
                        top_line.Color = color
                        set_layer_and_style(top_line, layer_map['stratum'])
                        
                        # 连接当前地层底部到下一个钻孔位置
                        pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_drill['x'], current_stratum['bottom_y'], 0])
                        pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [next_drill['x'], current_stratum['bottom_y'], 0])
                        bottom_line = model.AddLine(pt1, pt2)
                        bottom_line.Color = color
                        set_layer_and_style(bottom_line, layer_map['stratum'])
                        
                        # 连接尖灭点到底部线
                        pt1 = top_pinching_pt
                        pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [next_drill['x'], current_stratum['bottom_y'], 0])
                        connecting_line = model.AddLine(pt1, pt2)
                        connecting_line.Color = color
                        set_layer_and_style(connecting_line, layer_map['stratum'])
                
                # 场景3：当前钻孔没有该地层，下一个钻孔有（左孔无，右孔有 - 下尖灭）
                elif not current_stratum and next_stratum:
                    stratum_name = next_stratum.get('name', '')
                    color = stratum_color_map.get(stratum_name, 0)  # 默认使用当前图层颜色
                    
                    # 下尖灭：底部逐渐收窄，与下伏地层融合
                    # 查找下一个地层在下一个钻孔中的索引
                    next_stratum_index = -1
                    for j, s in enumerate(next_strata):
                        if s['code'] == code:
                            next_stratum_index = j
                            break
                    
                    # 下伏地层
                    underlying_stratum = next_strata[next_stratum_index + 1] if next_stratum_index < len(next_strata) - 1 else None
                    
                    # 绘制下尖灭
                    if underlying_stratum:
                        # 连接下一个地层底部到下伏地层顶部
                        pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [next_drill['x'], next_stratum['bottom_y'], 0])
                        # 计算尖灭点：下伏地层顶部和下一个地层底部的交点
                        # 假设尖灭在两个钻孔中间位置
                        mid_x = (current_drill['x'] + next_drill['x']) / 2
                        # 底部尖灭点：下伏地层顶部和下一个地层底部的交点
                        bottom_pinching_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, underlying_stratum['top_y'], 0])
                        
                        # 绘制底部尖灭线
                        bottom_line = model.AddLine(pt1, bottom_pinching_pt)
                        bottom_line.Color = color
                        set_layer_and_style(bottom_line, layer_map['stratum'])
                        
                        # 连接当前钻孔位置到下一个地层顶部
                        pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_drill['x'], next_stratum['top_y'], 0])
                        pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [next_drill['x'], next_stratum['top_y'], 0])
                        top_line = model.AddLine(pt1, pt2)
                        top_line.Color = color
                        set_layer_and_style(top_line, layer_map['stratum'])
                        
                        # 连接顶部线到尖灭点
                        pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [current_drill['x'], next_stratum['top_y'], 0])
                        pt2 = bottom_pinching_pt
                        connecting_line = model.AddLine(pt1, pt2)
                        connecting_line.Color = color
                        set_layer_and_style(connecting_line, layer_map['stratum'])
        
        # 9. 绘制地面线延伸
        # 最左侧钻孔地面线向左延伸1cm
        first_drill = drill_positions[0]
        last_drill = drill_positions[-1]
        ground_line_y = first_drill['top_y']
        
        # 左侧延伸
        left_extend_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [first_drill['x'] - cm_to_m(1.0), ground_line_y, 0])
        left_extend_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [first_drill['x'], ground_line_y, 0])
        line = model.AddLine(left_extend_start, left_extend_end)
        set_layer_and_style(line, layer_map['ground_line'])
        
        # 右侧延伸
        right_extend_start = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [last_drill['x'], ground_line_y, 0])
        right_extend_end = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [last_drill['x'] + cm_to_m(1.0), ground_line_y, 0])
        line = model.AddLine(right_extend_start, right_extend_end)
        set_layer_and_style(line, layer_map['ground_line'])
        
        # 10. 绘制底部矩形框
        # 根据模板要求：从剖面立柱标尺底，绘制到最后一个剖面钻孔向右1cm，位于剖面图底部距离1cm处
        rect_left_x = ruler_x  # 从剖面立柱标尺底开始
        rect_right_x = last_drill['x'] + cm_to_m(1.0)  # 最后一个剖面钻孔向右1cm
        rect_bottom_y = height - bottom_margin - cm_to_m(1.0)  # 剖面图底部距离1cm
        rect_height = cm_to_m(2.0)  # 矩形框高度2cm
        rect_top_y = rect_bottom_y + rect_height
        
        # 绘制矩形框
        rect_pt1 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rect_left_x, rect_top_y, 0])
        rect_pt2 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rect_right_x, rect_top_y, 0])
        rect_pt3 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rect_right_x, rect_bottom_y, 0])
        rect_pt4 = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [rect_left_x, rect_bottom_y, 0])
        
        line = model.AddLine(rect_pt1, rect_pt2)
        set_layer_and_style(line, layer_map['frame'])
        line = model.AddLine(rect_pt2, rect_pt3)
        set_layer_and_style(line, layer_map['frame'])
        line = model.AddLine(rect_pt3, rect_pt4)
        set_layer_and_style(line, layer_map['frame'])
        line = model.AddLine(rect_pt4, rect_pt1)
        set_layer_and_style(line, layer_map['frame'])
        
        # 11. 绘制钻孔孔深
        for drill in drill_positions:
            # 在矩形框中与钻孔向下延伸处添加钻孔孔深
            depth_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [drill['x'], rect_bottom_y + text_height, 0])
            text = model.AddText(f'{drill["final_depth"]:.2f}', depth_pt, text_height)
            set_layer_and_style(text, layer_map['text'], text_style_map['depth'])
        
        # 12. 绘制钻孔间距（使用实际间距乘以比例尺）
        for i in range(len(drilling_points) - 1):
            # 计算两个钻孔中间位置
            mid_x = (drill_positions[i]['x'] + drill_positions[i+1]['x']) / 2
            
            # 使用剖面线解析得到的勘探点间距乘以水平比例尺
            if i < len(point_spacings):
                actual_spacing = point_spacings[i]  # 实际间距（米）
                # 转换为显示间距（根据比例尺）
                display_spacing = actual_spacing  # 直接显示实际间距
            else:
                # 计算实际间距
                actual_spacing = abs(drill_positions[i+1]['x'] - drill_positions[i]['x']) / horizontal_scale_factor
                display_spacing = actual_spacing
            
            # 绘制间距值
            spacing_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [mid_x, rect_bottom_y + text_height, 0])
            text = model.AddText(f'{display_spacing:.2f}', spacing_pt, text_height)
            set_layer_and_style(text, layer_map['text'], text_style_map['scale'])
        
        # 13. 绘制标题和比例尺
        # 标题位置：图框顶部中央
        title_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width / 2, height - top_margin / 2, 0])
        title = f"工程地质剖面图"
        title_text = model.AddText(title, title_pt, text_height * 1.5)  # 标题文字高度是普通文字的1.5倍
        set_layer_and_style(title_text, layer_map['text'], text_style_map['title'])
        
        # 剖面编号位置：标题下方
        profile_code_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width / 2, height - top_margin / 2 - text_height * 1.5, 0])
        profile_code_text = model.AddText(profile_code, profile_code_pt, text_height * 1.2)  # 剖面编号文字高度是普通文字的1.2倍
        set_layer_and_style(profile_code_text, layer_map['text'], text_style_map['profile_code'])
        
        # 比例尺位置：图框右下角
        scale_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width - right_margin, bottom_margin, 0])
        scale_text = model.AddText(f"比例尺 1:{horizontal_scale}", scale_pt, text_height)
        set_layer_and_style(scale_text, layer_map['text'], text_style_map['scale'])
        
        # 日期位置：比例尺下方
        date_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [width - right_margin, bottom_margin - text_height, 0])
        date_text = model.AddText(f"日期 {datetime.now().strftime('%Y-%m-%d')}", date_pt, text_height)
        set_layer_and_style(date_text, layer_map['text'], text_style_map['scale'])
        
        logging.info("剖面图绘制完成")