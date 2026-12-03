# 下半拖影层的图生图提示词

使用 `top.png` 作为图像输入，输出 1536 × 1024。用输入图中可见的特征替换花括号。保留人物身份和机位。随后把结果保存为 `bottom.png`，交给合成脚本。

> A photographic long exposure of {subject, hair, clothing and accessories}, based on the supplied frame. Keep the same position, same size, same crop, chest-up for a portrait. Do not zoom in or out. Dissolve the subject into EXTREME horizontal motion trails, while keeping the main silhouette and the original light direction recognizable. Horizontal blur only - no vertical blur, no radial blur. Subdued cool-gray background with warm rim light where it exists in the source. No duplicate subjects or new objects. Do not add any text, letters, typography, logo or watermark.

场景和静物替换主体描述，删除胸像取景要求。若输出改变了景别，需重新生成再对齐。
