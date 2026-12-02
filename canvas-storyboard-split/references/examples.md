# 分镜示例

示例只演示字段写法与拆镜尺度，实际输出以画布本次提示词、角色表和场景表为准。

## 一、小说原文

原文：

> 沈砚推门进来，把沾血的刀放在桌上。林晚正在缝衣，针尖扎进指腹。“你杀了他？”她问。沈砚没答，只把刀推近半寸。

```json
{
  "shots": [
    {
      "scene": "沈宅堂屋",
      "characters": ["沈砚"],
      "looks": { "沈砚": "基础造型" },
      "props": ["血刀"],
      "speaker": "",
      "dialogue": "",
      "action": "沈砚推门跨进堂屋，反手带上门，走到桌前把血刀放下，刀身磕出一声轻响。",
      "shotSize": "全景",
      "camera": "跟",
      "durationSeconds": 4.5,
      "transition": "cut",
      "imagePrompt": "夜，沈宅堂屋，35mm 平视。沈砚在画面右侧·门槛外·侧身朝左，右手提刀，门缝透出屋内一盏油灯；林晚在画面左侧·桌边·背朝右对门而坐，低头缝衣。",
      "videoPrompt": "镜头跟在沈砚侧后方，随他进门移向桌前，停在桌面高度。",
      "sourceQuote": "沈砚推门进来，把沾血的刀放在桌上。"
    },
    {
      "scene": "沈宅堂屋",
      "characters": ["林晚"],
      "looks": { "林晚": "基础造型" },
      "props": [],
      "speaker": "林晚",
      "dialogue": "你杀了他？",
      "action": "林晚手指一颤，针尖扎进指腹，她抬头盯住沈砚，手里的衣裳滑到膝上。",
      "shotSize": "近景",
      "camera": "固定",
      "durationSeconds": 3.5,
      "transition": "cut",
      "imagePrompt": "50mm 近景，林晚坐在桌边，暖黄灯光从画面右侧照来，手指捏着针，指腹一点血珠。",
      "videoPrompt": "",
      "sourceQuote": "林晚正在缝衣，针尖扎进指腹。“你杀了他？”她问。"
    },
    {
      "scene": "沈宅堂屋",
      "characters": ["沈砚", "林晚"],
      "looks": { "沈砚": "基础造型", "林晚": "基础造型" },
      "props": ["血刀"],
      "speaker": "",
      "dialogue": "",
      "action": "沈砚不答，只把血刀朝林晚的方向推近半寸，刀尖停在桌沿。",
      "shotSize": "中景",
      "camera": "固定",
      "durationSeconds": 3,
      "transition": "cut",
      "imagePrompt": "35mm 中景，桌面占下三分之一，血刀横在两人之间；沈砚站在画面左侧，手仍按在刀柄上，林晚在右侧抬眼看他。",
      "videoPrompt": "刀身贴桌面滑出半寸后停住。",
      "sourceQuote": "沈砚没答，只把刀推近半寸。"
    }
  ],
  "cast": []
}
```

注意：示例假设“血刀”已在道具表中；若不在，需在 `cast` 里按 `kind:"prop"` 新建。`videoPrompt` 只补“刀身滑出半寸后停住”，没有重复 `action` 已经写过的推刀动作；三镜的站位、持刀与视线连续。本例是原文节选（11 秒），只演示字段写法与连戏，**不是完整剧情段的密度示范**——整段交付仍须按 SKILL.md「段级对白密度」核账（30 秒段画内开口 ≥7 次、纯无声 ≤25%、连续无声 ≤1 镜）；节选里首尾两个无声镜在完整段落中不得相邻，须由台词镜隔开或并镜。

## 二、用户剧本

剧本：

> 内景 病房 夜
> 陈默：（压低声）签字。
> 林舒：我不签。

```json
{
  "shots": [
    {
      "scene": "病房",
      "characters": ["陈默", "林舒"],
      "looks": { "陈默": "基础造型", "林舒": "病号服" },
      "props": ["病历夹"],
      "speaker": "陈默",
      "dialogue": "签字。",
      "action": "陈默把病历夹按到林舒面前，指尖压住纸页边缘。",
      "shotSize": "中景",
      "camera": "固定",
      "durationSeconds": 3,
      "transition": "cut",
      "imagePrompt": "夜，病房，35mm 中景。陈默在画面右侧·床右沿·身体前倾朝左，右手将病历夹抵在床栏上；林舒在画面左侧·床头·半坐靠床头板，面向陈默，双手攥着被角。",
      "videoPrompt": "",
      "sourceQuote": ""
    },
    {
      "scene": "病房",
      "characters": ["林舒"],
      "looks": { "林舒": "病号服" },
      "props": [],
      "speaker": "林舒",
      "dialogue": "我不签。",
      "action": "林舒把病历夹推回去，抬眼直视陈默，下颌绷紧。",
      "shotSize": "近景",
      "camera": "固定",
      "durationSeconds": 2.5,
      "transition": "cut",
      "imagePrompt": "50mm 近景，林舒半坐在床头，冷白灯光从画面左侧照来，病号服领口松垮。",
      "videoPrompt": "",
      "sourceQuote": ""
    }
  ],
  "cast": []
}
```

剧本模式的关键：两句台词逐字保留、说话人不变、不合并、不增加旁白；`sourceQuote` 可留空。示例假设“病历夹”已在道具表中。

## 三、用户已有分镜

原分镜写明：`镜1｜全景｜固定｜3秒｜cut｜夜，院门口，赵三蹲在石阶上抽烟`。

```json
{
  "shots": [
    {
      "scene": "院门口",
      "characters": ["赵三"],
      "looks": { "赵三": "基础造型" },
      "props": ["烟"],
      "speaker": "",
      "dialogue": "",
      "action": "赵三蹲在石阶上，低头吸一口烟，烟头亮起。",
      "shotSize": "全景",
      "camera": "固定",
      "durationSeconds": 3,
      "transition": "cut",
      "imagePrompt": "夜，院门口，24mm 全景，赵三蹲在石阶上，门灯从上方打下，石阶边散着几片落叶。",
      "videoPrompt": "",
      "sourceQuote": ""
    }
  ],
  "cast": []
}
```

已有分镜模式的关键：原稿的景别、运镜、时长、转场、场景、人物逐项转录，只补原稿没写的起幅细节；不合并、不新增镜头。

## 四、新资产 cast

若本镜出现角色表没有的人物“卖药老人”，且原文写明“穿灰布短褂，背一只竹篓”，他在本集有一句吆喝台词：

```json
{
  "cast": [
    {
      "kind": "character",
      "name": "卖药老人",
      "look": "",
      "appearance": "穿灰布短褂，背一只竹篓",
      "voice": "老年男声沙哑拖长，吆喝式叫卖腔"
    }
  ]
}
```

不要为新资产补原文没有的身高、五官或年龄；但有台词的新角色 `voice` 不留空——原文没写声音就按性别、年龄、身份与说话方式写一行简写声线。全程无台词的纯动作新角色 `voice` 才留空 `""`。
