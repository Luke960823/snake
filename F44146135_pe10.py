#需要先安裝curses套件
import curses 
import random

def main(stdscr):
    # 設定終端機 UI 環境
    curses.curs_set(0) # 隱藏游標，讓畫面看起來更乾淨
    stdscr.nodelay(1)  # 讓 getch() 變成非阻塞模式 (遊戲才不會停住等待玩家輸入)
    stdscr.keypad(1)   # 啟用鍵盤模式，以便順利接收方向鍵的輸入

    # (1) 根據終端機視窗大小初始化遊戲畫面
    sh, sw = stdscr.getmaxyx() # sh = 螢幕高度, sw = 螢幕寬度

    # (5) 生成障礙物：佔據畫面的 5%，且至少連續 5 格
    obstacles = set()
    target_obs_count = int(sh * sw * 0.05) # 計算 5% 的格子數量

    while len(obstacles) < target_obs_count:
        # 隨機決定障礙物的長度 (5 到 10 格之間，但不能超過螢幕長寬)
        length = random.randint(5, max(5, min(10, sh, sw)))
        is_horizontal = random.choice([True, False]) # 隨機決定水平或垂直排列
        start_y = random.randint(0, sh - 1)
        start_x = random.randint(0, sw - 1)

        for i in range(length):
            y = start_y + (0 if is_horizontal else i)
            x = start_x + (i if is_horizontal else 0)
            # 使用 % 取餘數，確保生成的障礙物座標不會超出邊界
            obstacles.add((y % sh, x % sw))

    # 在遊戲開始前先畫出所有的障礙物
    for y, x in obstacles:
        try:
            # 使用 curses.A_REVERSE 達成要求中「反轉顏色 (inverted color)」的效果
            stdscr.addstr(y, x, ' ', curses.A_REVERSE) 
        except curses.error:
            pass

    # (2) 初始化貪食蛇：初始長度為 3 單位，預設向右移動
    snake = [(sh//2, sw//2), (sh//2, sw//2 - 1), (sh//2, sw//2 - 2)]
    direction = curses.KEY_RIGHT

    # 輔助函式：(4) 在隨機且空白的位置生成食物
    def spawn_food():
        while True:
            y = random.randint(0, sh - 1)
            x = random.randint(0, sw - 1)
            # 確保食物不會生在蛇的身體或障礙物上
            if (y, x) not in snake and (y, x) not in obstacles:
                return y, x

    # 生成兩種食物：普通食物 (π) 與特殊食物 (X)
    normal_food = spawn_food()
    special_food = spawn_food()
    
    # 確保剛開局兩種食物不會剛好重疊
    while special_food == normal_food:
        special_food = spawn_food()

    # 記錄吃到的食物數量與遊戲結束原因
    normal_eaten = 0
    special_eaten = 0
    reason = ""

    # 遊戲迴圈的控制變數
    paused = False
    base_timeout = 100
    current_timeout = base_timeout

    while True:
        # 控制遊戲更新的速度 (數字越小蛇跑越快)
        stdscr.timeout(current_timeout)
        key = stdscr.getch()

        # (8) 玩家可以按下空白鍵 (whitespace) 來暫停或繼續遊戲
        if key == ord(' '):
            paused = not paused

        if paused:
            continue

        # 處理方向鍵並實作 (6) 按方向鍵時的加速效果
        if key in [curses.KEY_UP, curses.KEY_DOWN, curses.KEY_LEFT, curses.KEY_RIGHT]:
            # 防止蛇直接 180 度回頭咬到自己
            if (key == curses.KEY_UP and direction != curses.KEY_DOWN) or \
               (key == curses.KEY_DOWN and direction != curses.KEY_UP) or \
               (key == curses.KEY_LEFT and direction != curses.KEY_RIGHT) or \
               (key == curses.KEY_RIGHT and direction != curses.KEY_LEFT):
                direction = key

            # 當玩家按下方向鍵時，縮短 timeout 時間讓蛇稍微加速
            current_timeout = int(base_timeout * 0.6)
        else:
            # 沒有按按鍵時恢復正常速度
            current_timeout = base_timeout

        # 根據當前方向計算新的蛇頭座標
        head = snake[0]
        if direction == curses.KEY_UP:
            new_head = (head[0] - 1, head[1])
        elif direction == curses.KEY_DOWN:
            new_head = (head[0] + 1, head[1])
        elif direction == curses.KEY_LEFT:
            new_head = (head[0], head[1] - 1)
        elif direction == curses.KEY_RIGHT:
            new_head = (head[0], head[1] + 1)

        # (7) 邊界穿透邏輯：使用取餘數 (%) 讓蛇碰到邊界時從另一邊出來
        new_head = (new_head[0] % sh, new_head[1] % sw)

        # (5) 檢查遊戲結束條件
        if new_head in snake:
            reason = "蛇撞到自己了！ (Collided with itself)"
            break
        if new_head in obstacles:
            reason = "蛇撞到障礙物了！ (Collided with an obstacle)"
            break

        # 將新的蛇頭加到蛇的陣列最前面
        snake.insert(0, new_head)

        # (3) 處理吃食物的邏輯
        if new_head == normal_food:
            # 吃到普通食物 (π)
            normal_eaten += 1
            normal_food = spawn_food()
            # 這裡不移除尾巴 (snake.pop())，所以蛇會變長 1 單位
        elif new_head == special_food:
            # 吃到特殊食物 (X)
            special_eaten += 1
            special_food = spawn_food()
            
            snake.pop() # 先移除這回合移動該移除的尾巴
            # 額外再移除一截尾巴讓蛇縮短 1 單位，但長度不能小於等於 1
            if len(snake) > 1: 
                tail_to_remove = snake.pop()
                try:
                    # 將畫面上被縮短的尾巴用空白覆蓋掉
                    stdscr.addstr(tail_to_remove[0], tail_to_remove[1], ' ')
                except curses.error:
                    pass
        else:
            # 如果沒有吃到食物，就正常移動 (移除最後一節尾巴)
            tail = snake.pop()
            try:
                stdscr.addstr(tail[0], tail[1], ' ')
            except curses.error:
                pass

        # 在畫面上繪製蛇的新位置
        try:
            stdscr.addstr(new_head[0], new_head[1], 'O') # 畫出蛇頭
            if len(snake) > 1:
                stdscr.addstr(snake[1][0], snake[1][1], 'o') # 把舊的頭變成身體
        except curses.error:
            pass

        # 繪製食物
        try:
            stdscr.addstr(normal_food[0], normal_food[1], 'π') # 普通食物
            stdscr.addstr(special_food[0], special_food[1], 'X') # 特殊食物
        except curses.error:
            pass

        stdscr.refresh() # 刷新畫面顯示最新狀態

    return normal_eaten, special_eaten, reason

if __name__ == "__main__":
    try:
        # 使用 curses.wrapper 執行遊戲，這樣在程式出錯時才不會把終端機弄壞
        n_food, s_food, end_reason = curses.wrapper(main)
        
        # (9) 遊戲結束後，印出統計結果
        print("=== 遊戲結束 (Game Over) ===")
        print(f"結束原因: {end_reason}")
        print(f"吃到普通食物 (π) 的數量: {n_food}")
        print(f"吃到特殊食物 (X) 的數量: {s_food}")
    except Exception as e:
        print(f"發生錯誤: {e}")
        print("\n注意：如果您使用的是 Windows 系統，必須先安裝 curses 模組。")
        print("請在終端機執行此指令：pip install windows-curses")