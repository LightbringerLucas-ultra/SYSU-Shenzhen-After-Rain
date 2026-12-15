"""从剪辑工程输出片尾字层。当前文件不会被保存。
调用方式见调色说明。此脚本只能在 Blender 中运行。
"""
import bpy,sys
from pathlib import Path
s=bpy.context.scene
ed=s.sequence_editor
assert ed and sum(1 for m in ed.strips if m.type=='TEXT')>=2,'需要先打开 02_剪辑与声音.blend'
output=Path(bpy.data.filepath).resolve().parent/'Titles'
if '--' in sys.argv and sys.argv.index('--')+1<len(sys.argv):output=Path(sys.argv[sys.argv.index('--')+1]).resolve()
for m in ed.strips:
 if m.type=='MOVIE':m.mute=True
s.frame_start=704;s.frame_end=768;s.render.film_transparent=True
s.render.image_settings.media_type='IMAGE'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='16';s.render.image_settings.compression=30
s.render.filepath=str(output/'T_');s.render.use_overwrite=True
s.frame_set(s.frame_start)
bpy.ops.render.render(animation=True)
