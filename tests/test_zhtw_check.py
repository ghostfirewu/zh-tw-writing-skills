"""zh-tw-guard 檢查器的驗收測試。用法：python3 tests/test_zhtw_check.py（全過印 ALL PASS，否則以代碼 1 結束）"""
import os
import sys
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.environ.get('ZHTW_CHECK', os.path.join(ROOT, 'skills', 'zh-tw-guard', 'scripts', 'zhtw_check.py'))
spec = importlib.util.spec_from_file_location('zhtw_check', SCRIPT)
zc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(zc)

failures = []


def expect(cond, name):
    print(('  ok   ' if cond else '  FAIL ') + name)
    if not cond:
        failures.append(name)


def matches(text, cat=None, **kw):
    return [h['match'] for h in zc.check_text(text, **kw) if cat is None or h['category'] == cat]


# 簡體字
expect(len(zc.gb_only_chars()) == 2380, 'GB2312 有、Big5 無的漢字共 2380 個')
expect(matches('这个东西', '簡體') == ['这', '个', '东'], '抓到簡體字（这个东）')
expect(matches('這個東西很好', '簡體') == [], '正體字不誤報')
for txt in ('酶的活性', '多肽鏈', '苷類', '吲哚', '萘', '呋喃', '喹啉', '苯醌', '尿素又稱脲'):
    expect(matches(txt, '簡體') == [], f'台灣正字（Big5 未收）不算簡體：{txt}')
expect(not (zc.taiwan_chars() & set('这个东着叶广')), '台灣正字清單不含簡體字與異體字（这个东着叶广）')

# 簡體補充：簡體形也在 Big5 次常用字區的字（GB2312 減 Big5 抓不到）
expect(matches('与气候有关的体验', '簡體') == ['与', '气', '关', '体', '验'], '簡體補充：与、气、体')
expect(matches('价格优惠，确认机构', '簡體') == ['价', '优', '确', '认', '机', '构'], '簡體補充：价、优、确、机、构')
expect(not (set(zc.extra_simplified()) & zc.gb_only_chars()), '簡體補充不重複列原判準已抓到的字')
expect(not (set(zc.extra_simplified()) & set('庄涂淀')), '簡體補充不收 庄、涂、淀')
for txt in ('手頭拮据', '胜肽鏈', '万俟卨', '南宮适', '党項人', '白洋淀', '涂先生', '內埔庄', '与謝野晶子'):
    expect(matches(txt, '簡體') == [], f'簡體補充：排除詞或不收，不報：{txt}')
for txt, word in (('万一下雨', '万'), ('与那些人', '与'), ('党員大會', '党'), ('柜子', '柜'), ('正确', '确'),
                  ('种類很多', '种'), ('胜利', '胜'), ('苹果', '苹'), ('适合', '适')):
    expect(matches(txt, '簡體') == [word], f'簡體補充加排除詞後照報：{txt}')
expect(matches('手頭拮据，数据不足', '簡體') == ['数', '据'], '排除詞只蓋住自己那一處')
expect(matches('涂料、糊涂、淀粉、沉淀', '一簡多繁') == ['涂料', '糊涂', '淀粉', '沉淀'], '一簡多繁：涂、淀看二字組')
expect(matches('涂先生住在淀川旁', '一簡多繁') == [], '一簡多繁：姓涂、地名淀川不報')

# 一簡多繁
expect(matches('我們以后再說', '一簡多繁') == ['以后'], '一簡多繁：以后')
expect(matches('皇后與太后', '一簡多繁') == [], '一簡多繁：排除詞（皇后、太后）不報')
expect(matches('距離三公里', '一簡多繁') == [], '一簡多繁：公里不報')

# 錯轉
expect(matches('他的頭發很長', '錯轉') == ['頭發'], '錯轉繁：頭發')
expect(matches('他的頭髮很長', '錯轉') == [], '錯轉繁：正確寫法不報')

# 用語：先比長詞
expect(matches('音視頻剪輯', '用語') == ['音視頻'], '長詞優先：音視頻只報一次，不再報視頻')
expect(matches('短視頻平台', '用語') == ['短視頻'], '長詞優先：短視頻')
expect(matches('他是程序員', '用語') == ['程序員'], '長詞優先：程序員不被拆成程序')
sug = {h['match']: h['suggestion'] for h in zc.check_text('看視頻', only=('用語',))}
expect(sug.get('視頻') == '影片', '視頻 → 影片')

# 用語：排除詞與級別
expect(matches('申請程序很繁瑣', '用語') == [], '排除詞：申請程序不報')
expect(matches('這個程序跑不動', '用語') == ['程序'], 'B 級：程序（程式義）照報')
expect(matches('水平面上', '用語') == [], '排除詞：水平面不報')
expect(matches('質量守恆定律', '用語') == [], '排除詞：質量守恆不報')
expect(matches('在線上互動', '用語') == [], '排除詞：在線上不報')
expect(matches('這個程序跑不動', '用語', level=('A',)) == [], '--level A 時不報 B 級')

# 程式碼區塊不查用語、仍查簡體
md = '正文的視頻\n```\nvideo = "視頻"\n这\n```\n行內 `視頻` 不算'
hits = zc.check_text(md)
expect([h['line'] for h in hits if h['category'] == '用語'] == [1], '程式碼區塊與行內程式碼不查用語')
expect([h['line'] for h in hits if h['category'] == '簡體'] == [4], '程式碼區塊內仍查簡體字')

# 台灣正常用法不誤報（對抗審查抓到的誤報，留作回歸測試）
for txt in ('交互作用', '菠蘿麵包', '仿真槍', '社會網絡', '摩托車', '農田渠道', '資本積累'):
    expect(matches(txt, '用語') == [], f'不誤報：{txt}')
expect(matches('系上的老師', '一簡多繁') == [], '不誤報：系上的老師')
expect(all(h['level'] == 'B' for h in zc.check_text('土豆', only=('用語',))), '土豆只列 B 級（台灣多指花生）')
sug = {h['match']: h['suggestion'] for h in zc.check_text('共情', only=('用語',))}
expect(sug.get('共情') == '同理／同理心', '共情 → 同理／同理心（不是共鳴）')

# 命令列：--only 逗號分隔，檔名放前放後都可以
import subprocess  # noqa: E402
import tempfile  # noqa: E402
with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False, encoding='utf-8') as f:
    f.write('這個視頻\n以后再說\n')
for args in (['--only', '簡體,一簡多繁', f.name], [f.name, '--only', '簡體,一簡多繁']):
    p = subprocess.run([sys.executable, SCRIPT] + args, capture_output=True)
    out = p.stdout.decode('utf-8')
    expect(p.returncode == 1 and '以后' in out and '視頻' not in out, f'CLI：{" ".join(a for a in args if a != f.name)}（檔名{"在後" if args[-1] == f.name else "在前"}）')
p = subprocess.run([sys.executable, SCRIPT, '--only', '不存在', f.name], capture_output=True)
expect(p.returncode == 2, 'CLI：--only 給錯類別 → 結束代碼 2')
p = subprocess.run([sys.executable, SCRIPT, '--level', 'A', '-'], input='申請程序\n'.encode('utf-8'), capture_output=True)
expect(p.returncode == 0, 'CLI：標準輸入、只有 B 級語境詞 → 結束代碼 0')
os.unlink(f.name)

# 結束代碼語意
expect(zc.is_blocking({'category': '用語', 'level': 'B'}) is False, 'B 級用語不算需處理項')
expect(zc.is_blocking({'category': '簡體', 'level': ''}) is True, '簡體字算需處理項')

# 跨詞誤判：「構建」不能命中「架構＋建議」
expect(matches('附上書稿架構建議', '用語') == [], '排除詞：架構建議不報（架構＋建議）')
for t in ('文章結構建議', '研究機構建立資料庫', '虛構建築', '解構建築'):
    expect(matches(t, '用語') == [], f'排除詞：{t}不報（「構」屬前一個詞）')
expect(matches('構建資料模型', '用語') == ['構建'], 'A 級：構建照報')

# D 組：長詞修正既有短詞的錯誤替換
for txt, want in (('買了一台打印機', '印表機'), ('打視頻電話', '視訊電話'), ('搭公交車', '公車')):
    hits = zc.check_text(txt, only=('用語',))
    expect(len(hits) == 1 and hits[0]['suggestion'] == want, f'長詞優先：{txt} → {want}（只報一次）')

# D 組：A 級照報
for txt, word in (('清一下緩存', '緩存'), ('這顆芯片', '芯片'), ('開了三個線程', '線程'),
                  ('寫個博客', '博客'), ('洗髮水用完了', '洗髮水'), ('分泌信息素', '信息素'),
                  ('雜誌的流媒體專欄', '流媒體'), ('拿手電照一下', '手電')):
    expect(matches(txt, '用語') == [word], f'A 級：{word}')
sug = {h['match']: h['suggestion'] for h in zc.check_text('信息素', only=('用語',))}
expect(sug.get('信息素') == '費洛蒙', '長詞優先：信息素 → 費洛蒙（不是資訊素）')

# D 組：台灣正常用法不誤報（跨詞界）
for txt in ('主流媒體', '明顯存在', '公文檔案', '數字符號', '數字符合', '博客來', '安全屏障',
            '我們上網吧', '打包郵寄', '重返現場', '自動檔案', '日系專門店', '手電筒', '致死機率',
            '刷新紀錄', '和平進程', '檢查項目', '來回車資', '小區域', '自帶便當', '新建大樓',
            '收集成冊', '登錄資料', '列車間距', '日常量測', '確實時常', '換成具體事實時', '其實時間不夠', '加快進度', '結合同學'):
    expect(matches(txt, '用語') == [], f'不誤報：{txt}')

# D 組：B 級
for txt, word in (('刷新網頁', '刷新'), ('激活帳號', '激活'), ('寫好的調用', '調用'), ('簽合同', '合同')):
    hits = zc.check_text(txt, only=('用語',))
    expect([h['match'] for h in hits] == [word] and hits[0]['level'] == 'B', f'B 級：{word}')

# A 級詞跨詞界、專名的誤報
for txt in ('菌絲在組織內存在多年', '倉庫內存放三批貨', '以三項指標量化成效', '目標量偏高', '主線程式已更新', '離線程式',
            '內文檔已交給美編', '全文檔另外寄出', '字節跳動', '臺灣獼猴桃', '獼猴桃科植物', '稍微調用詞', '強調用水安全'):
    expect(matches(txt, '用語') == [], f'不誤報：{txt}')
for txt, word in (('內存不足', '內存'), ('內存有限', '內存'), ('標量與矢量', '標量'), ('多線程', '線程'),
                  ('請看本文檔', '文檔'), ('佔四個字節', '字節'), ('呼叫端調用函式', '調用')):
    expect(word in matches(txt, '用語'), f'加排除詞後照報：{txt}')
hits = zc.check_text('買一盒獼猴桃', only=('用語',))
expect([(h['match'], h['level']) for h in hits] == [('獼猴桃', 'B')], 'B 級：獼猴桃（台灣也是植物名）')

# 字形類的跨詞誤報：錯轉排除.txt、一簡多繁的排除詞、台灣正字
for txt in ('兒童心理發展', '公司治理發揮作用', '處理發票', '經理發現問題', '比上次精準許多', '取得標準許可',
            '攸關系統安全', '相關系統停機', '相關系所', '額頭發燙', '在街頭發傳單', '這批準備出貨', '重複原因',
            '兩隻有斑點', '每隻是三公斤', '喝茶幾次', '三分鐘情境劇', '輕鬆樹立榜樣',
            '回頭發現鑰匙不見', '口頭發表論文', '辦理發放作業', '其中三隻有斑點', '公關系主任', '這批準時到貨',
            '水龍頭發出怪聲', '石頭發亮', '他覺得頭發脹', '重複原則', '十分鐘情節'):
    expect(matches(txt, '錯轉') == [], f'錯轉不誤報：{txt}')
for txt, word in (('他去理發', '理發'), ('整理發型', '理發'), ('不準許進入', '準許'), ('沒有關系', '關系'),
                  ('人際關系統計', '關系'), ('頭發燙壞了', '頭發'), ('主管批準了', '批準'), ('等主管批準時', '批準'), ('這隻是開始', '隻是'),
                  ('這隻有三個', '隻有'), ('搬動茶幾', '茶幾'), ('相關系數', '關系'), ('批準備查', '批準'), ('批準備案', '批準'),
                  ('週三隻有上午看診', '隻有'), ('星期四隻是彩排', '隻是'), ('經理發型', '理發'), ('助理發型設計師', '理發'),
                  ('管理發廊', '理發'), ('額頭發際線', '頭發'), ('街頭發型', '頭發'), ('頭發暈染', '頭發'), ('心理發展與理發', '理發'),
                  ('沒有關系所以不用道歉', '關系'), ('我十分鐘情於古典音樂', '鐘情'), ('阿龍頭發太長了', '頭發'),
                  ('小石頭發型很好看', '頭發'), ('扯到頭發疼得大叫', '頭發'), ('洗完頭發脹脹的', '頭發'),
                  ('傷勢嚴重複原很慢', '複原')):
    expect(matches(txt, '錯轉') == [word], f'錯轉加排除詞後照報：{txt}')
for txt in ('外面包裝紙', '桌面包含圖示', '地面粉塵', '畫面包含三個人', '版面包含標題', '頁面包含連結', '裡面包著糖', '牆面粉刷', '書面條款', '版面條列'):
    expect(matches(txt, '一簡多繁') == [], f'一簡多繁不誤報：{txt}')
for txt, word in (('剛出爐的面包', '面包'), ('配上面包吃', '面包'), ('面包裝進袋子', '面包'), ('一碗面條', '面條')):
    expect(matches(txt, '一簡多繁') == [word], f'一簡多繁加排除詞後照報：{txt}')
for txt in ('擀麵棍', '菝葜', '瑤珉'):
    expect(matches(txt, '簡體') == [], f'台灣正字不算簡體：{txt}')
for txt in ('挑高清水模', '提高清晰度', '在構圖標注尺寸', '改成中文檔名', '多變量分析', '多變量迴歸', '最高清償額', '單變量統計'):
    expect(matches(txt, '用語') == [], f'不誤報：{txt}')
for txt, word in (('高清畫面', '高清'), ('點選圖標', '圖標'), ('中文文檔', '文檔'), ('宣告一個變量', '變量'), ('宣告許多變量', '變量'),
                  ('請幫我挑高清電視', '高清'), ('可以提高清畫質', '高清'), ('提升高清畫質', '高清')):
    expect(matches(txt, '用語') == [word], f'加排除詞後照報：{txt}')

# v1.10.0：「圖標」「變量」的排除詞加長，跨詞照樣不報、真的誤用要報
for txt in ('地圖標出三個地點', '附圖標明尺寸', '製圖標準', '構圖標準', '地圖標示', '插圖標題', '應變量測', '改變量產時程', '救災應變量能', '改變量化方式'):
    expect(matches(txt, '用語') == [], f'排除詞加長後仍不誤報：{txt}')
for txt, word in (('圖標出現在右上角', '圖標'), ('圖標明顯太小', '圖標'), ('圖標準備好了', '圖標'), ('這個變量能存字串', '變量'),
                  ('變量產生的方式', '變量'), ('變量測試', '變量'), ('把變量化簡', '變量')):
    expect(matches(txt, '用語') == [word], f'排除詞加長後照報：{txt}')

# v1.10.1：「連字符」「不變量」是台灣的正式譯名，不報；長得像的真誤用照報
for txt in ('兩個單字之間加連字符', '換行處的自動連字符', '迴圈不變量', '這個量是絕熱不變量'):
    expect(matches(txt, '用語') == [], f'正式譯名不誤報：{txt}')
for txt, word in (('連續字符', '字符'), ('連接字符的方法', '字符'), ('串連字符串', '字符串'),
                  ('不可變量', '變量'), ('不同變量', '變量')):
    expect(matches(txt, '用語') == [word], f'正式譯名放行後照報：{txt}')

# v1.10.0：簡體補充增列、一簡多繁增列
for ch in '岭痒听虫洒羡栖茧篱瓮肮泞吨踊忏炖虮蚝凄蝎儿挂扑':
    expect(matches(f'甲{ch}乙', '簡體') == [ch], f'簡體補充增列：{ch}')
for txt in ('お洒落', '洒家是也', '栖栖遑遑', '有栖川', '鳥栖市', '踊り', '伊豆的踊子', '日本舞踊', '凄い', '凄腕'):
    expect(matches(txt, '簡體') == [], f'簡體補充增列：排除詞不報：{txt}')
for txt, ch in (('陽光洒落', '洒'), ('兩栖栖息地', '栖栖'), ('候鳥栖息', '栖'), ('有栖息地', '栖'), ('踊躍報名', '踊'), ('鼓舞踊躍', '踊'), ('凄涼', '凄')):
    expect(''.join(matches(txt, '簡體')) == ch, f'簡體補充增列：排除詞外照報：{txt}')
expect(not (set(zc.extra_simplified()) & set('痴荐帘粘侄眯岩台')), '台灣也常用的字不收進簡體補充（痴、荐、帘……）')
for w in ('破坏', '好坏', '愿意', '心愿', '丰富', '丰收', '雇佣', '佣人', '夸張', '浮夸'):
    expect(matches(w, '一簡多繁') == [w], f'一簡多繁增列：{w}')
for txt in ('拉坏成形', '鄉愿', '鄉愿意識', '張三丰收徒', '丰采', '佣金', '抽佣人員', '夸父追日', '夸克'):
    expect(matches(txt, '一簡多繁') == [], f'一簡多繁增列：正常用法不報：{txt}')
for txt, w in (('故鄉愿意接納', '愿意'), ('今年丰收', '丰收'), ('家裡的佣人', '佣人')):
    expect(matches(txt, '一簡多繁') == [w], f'一簡多繁增列：排除詞外照報：{txt}')

# 兩份共用清單必須一致（manuscript-check 的設定檔是 zh-tw-guard 的複本）
for name in ('一簡多繁.txt', '錯轉.txt', '錯轉排除.txt', '台灣正字.txt', '簡體補充.txt'):
    a = open(os.path.join(ROOT, 'skills', 'zh-tw-guard', 'data', name), encoding='utf-8-sig').read()
    b = open(os.path.join(ROOT, 'skills', 'manuscript-check', 'scripts', '設定', name), encoding='utf-8-sig').read()
    expect(a == b, f'{name} 兩份一致（zh-tw-guard/data 與 manuscript-check/scripts/設定）')

# references/terms.md 的表格詞與 data/terms.tsv 必須對得上（刻意不收的詞列在白名單）
import re  # noqa: E402
NOT_IN_TSV = {'通過', '挺（副詞）', '句末「來著」', '泛用動詞「整」「搞」'}
md = open(os.path.join(ROOT, 'skills', 'zh-tw-guard', 'references', 'terms.md'), encoding='utf-8').read()
tsv = {r[0] for r in zc.terms()}
md_words = set()
for line in md.splitlines():
    if not line.startswith('|') or '---' in line:
        continue
    cells = [c.strip() for c in line.strip('|').split('|')]
    if cells[0] in ('中國用語', '詞', '痕跡'):
        continue
    if '→' in cells[0]:
        md_words.add(cells[0].split('→')[0].strip())
        continue
    for c in (cells[0], cells[2] if len(cells) == 4 else None):
        if c and c != '—':
            md_words.update(w.strip() for w in re.split(r'\s*[／/]\s*', c))
missing = sorted(md_words - tsv - NOT_IN_TSV)
expect(not missing, f'terms.md 的詞都在 terms.tsv（缺：{missing}）')
extra = sorted(w for w in tsv if w not in md)
expect(not extra, f'terms.tsv 的詞都寫在 terms.md（多：{extra}）')

print()
if failures:
    print(f'{len(failures)} 項失敗')
    sys.exit(1)
print('ALL PASS')
