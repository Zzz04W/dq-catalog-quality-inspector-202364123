#!/usr/bin/env python3
"""以学生模板为底稿生成题目A期末大作业报告。作者：张智祚 202364123"""
from pathlib import Path

from tencent_docx import Document, McpClient
from tencent_docx.table import Table

BASE = Path('/Users/zhangzhizuo/Desktop/期末大作业交付包_23级大数据（数据管理方向）班')
TPL = BASE / '23级大数据（数据管理方向）班/《人工智能工具应用实践》期末大作业-23级大数据（数据管理方向）班.docx'
OUT = BASE / '交付产物/202364123-张智祚-企业数据资产目录与质量巡检助手/04_报告/202364123-张智祚-企业数据资产目录与质量巡检助手.docx'
MD = BASE / '交付产物/202364123-张智祚-企业数据资产目录与质量巡检助手/02_分析/报告正文.md'

client = McpClient()
try:
    client.call('close_file', file_id=str(OUT), force=True)
except Exception:
    pass

doc = Document(str(OUT), client=client)
ref = Document(str(TPL), client=client)

# 取模板样式样本（清空前）
h1 = next(p for p in ref.paragraphs if p.style and p.style.name == 'Heading 1' and p.text.strip().startswith('一、总体介绍'))
body = next(p for p in ref.paragraphs if p.style and p.style.name == 'Normal' and len(p.text.strip()) > 80)

# 封面信息
replacements = {
    '大作业名称：题目A、题目B（二选一）': '大作业名称：题目A：企业数据资产目录与质量巡检助手',
    '姓    名：_        _             _': '姓    名：张智祚',
    '年    级：23级': '年    级：2023级',
    '专业班级：23级大数据（数据管理方向）班': '专业班级：2023级大数据管理与应用3班',
    '学    号：_____           _      _': '学    号：202364123',
}
for old, new in replacements.items():
    print('cover replace', doc.replace(old, new))

# 删除旧目录域（标题 + 全部条目），稍后整体重建
blocks = list(doc.iter_inner_content())
toc_start = next(i for i, b in enumerate(blocks) if type(b).__name__ == 'Paragraph' and b.text.strip() == '目 录')
toc_end = toc_start
for i in range(toc_start + 1, len(blocks)):
    b = blocks[i]
    st = getattr(getattr(b, 'style', None), 'name', '') or ''
    if type(b).__name__ == 'Paragraph' and st.lower().startswith('toc'):
        toc_end = i
    else:
        break
# 目录域的结束标记位于后续空段落中，必须一起删除
while toc_end + 1 < len(blocks):
    b = blocks[toc_end + 1]
    if type(b).__name__ != 'Paragraph' or b.text.strip():
        break
    runs = b._block().get('runs', [])
    if not any(r.get('t') in ('\x15', '\x04') for r in runs):
        break
    toc_end += 1
toc_blocks = blocks[toc_start:toc_end + 1]
doc.apply_edit_plan([
    {'op': 'delete_paragraph', 'target_para_id': b._id} for b in toc_blocks
    if type(b).__name__ == 'Paragraph' and getattr(b, '_id', None)
])
print('deleted toc blocks', len(toc_blocks))

# 删除模板 A/B 正文，保留封面、评分表和目录标题
blocks = list(doc.iter_inner_content())
start = next(i for i, b in enumerate(blocks)
             if type(b).__name__ == 'Paragraph' and b.text.strip().startswith('题目A：企业数据资产目录与质量巡检助手'))
ops = []
for b in blocks[start:]:
    if isinstance(b, Table) or type(b).__name__ == 'Table':
        ops.append({'op': 'delete_table', 'table_id': b.table_id})
    else:
        pid = getattr(b, '_id', None)
        if pid:
            ops.append({'op': 'delete_paragraph', 'target_para_id': pid})
doc.apply_edit_plan(ops)
print('deleted template body blocks', len(ops))

# 插入正式报告正文与图片
inserted = doc.insert_markdown(MD)
print('inserted blocks', len(inserted), 'warnings', inserted.warnings)

# 对齐标题与正文格式
all_paras = []
for b in inserted:
    if type(b).__name__ == 'Paragraph':
        all_paras.append(b)
    elif type(b).__name__ == 'Table':
        for row in b.rows:
            for cell in row.cells:
                all_paras.extend(cell.paragraphs)

heads1 = [p for p in all_paras if p.style and p.style.name == 'Heading 1']
if heads1:
    doc.copy_format_from(heads1, h1)
texts = [p for p in all_paras if p.style and p.style.name == 'Normal' and getattr(p, 'list_level', None) is None and p.text.strip()]
if texts:
    doc.copy_format_from(texts, body, keep_run_keys=['bold'])

# 主章节另起页
for p in heads1:
    t = p.text.strip()
    if t[:2] in ('一、', '二、', '三、', '四、', '五、', '六、', '七、', '八、') or t.startswith('附录'):
        p.paragraph_format.page_break_before = True

# 重建目录
anchor = next((p for p in doc.paragraphs if p.text.strip().startswith('注：本表与《评分标准》文档一致')), None)
if anchor:
    doc.insert_toc(after=anchor, title='目 录', levels=(1, 2))
else:
    doc.insert_toc(title='目 录', levels=(1, 2))

# 页脚页码
try:
    doc.sections[0].footer.add_page_number('- {PAGE} -')
except Exception as e:
    print('footer page number skipped:', e)

doc.mark_aigc()
doc.save()
print('saved', OUT)
ref.close()
