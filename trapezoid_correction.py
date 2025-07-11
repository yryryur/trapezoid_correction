import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import os

class TrapezoidCorrection:
    def __init__(self, root):
        self.root = root
        self.root.title("台形補正ツール")
        self.root.geometry("1200x800")
        
        # 変数の初期化
        self.image_paths = []
        self.current_image_index = 0
        self.original_image = None
        self.display_image = None
        self.canvas_image = None
        self.points = []
        self.scale_factor = 1.0
        self.canvas_width = 800
        self.canvas_height = 600
        self.image_offset_x = 0
        self.image_offset_y = 0
        
        # 拡大図表示用の変数
        self.zoom_canvas = None
        self.zoom_photo = None
        self.zoom_factor = 4.0
        self.zoom_size = 100
        self.crosshair_lines = []
        
        self.setup_gui()
        
    def setup_gui(self):
        # メインフレーム
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # コントロールフレーム
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # ボタン
        ttk.Button(control_frame, text="画像を選択", command=self.select_images).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="点をクリア", command=self.clear_points).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="台形補正実行", command=self.apply_correction).pack(side=tk.LEFT, padx=(0, 5))
        
        # 画像選択用のコンボボックス
        self.image_var = tk.StringVar()
        self.image_combo = ttk.Combobox(control_frame, textvariable=self.image_var, state="readonly", width=30)
        self.image_combo.pack(side=tk.LEFT, padx=(10, 0))
        self.image_combo.bind('<<ComboboxSelected>>', self.on_image_selected)
        
        # メイン表示エリア
        display_frame = ttk.Frame(main_frame)
        display_frame.pack(fill=tk.BOTH, expand=True)
        
        # キャンバスフレーム（境界線を見やすくするため）
        canvas_frame = ttk.Frame(display_frame, relief=tk.SUNKEN, borderwidth=2)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # キャンバス
        self.canvas = tk.Canvas(canvas_frame, width=self.canvas_width, height=self.canvas_height, 
                               bg='lightgray', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Motion>", self.on_canvas_motion)
        self.canvas.bind("<Leave>", self.on_canvas_leave)
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
        # 情報パネル
        info_frame = ttk.Frame(display_frame, width=250)
        info_frame.pack(side=tk.RIGHT, fill=tk.Y)
        info_frame.pack_propagate(False)
        
        # 情報ラベル
        ttk.Label(info_frame, text="選択した点:").pack(anchor=tk.W, pady=(0, 5))
        self.points_text = tk.Text(info_frame, height=6, width=30)
        self.points_text.pack(fill=tk.X, pady=(0, 10))
        
        # 拡大図フレーム
        zoom_frame = ttk.LabelFrame(info_frame, text="拡大図", padding=5)
        zoom_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 拡大図用キャンバス
        self.zoom_canvas = tk.Canvas(zoom_frame, width=200, height=200, bg='white', relief=tk.SUNKEN, bd=1)
        self.zoom_canvas.pack()
        
        # 拡大図設定
        zoom_control_frame = ttk.Frame(zoom_frame)
        zoom_control_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(zoom_control_frame, text="拡大倍率:").pack(side=tk.LEFT)
        self.zoom_var = tk.StringVar(value="4")
        zoom_spinbox = ttk.Spinbox(zoom_control_frame, from_=2, to=10, width=5, textvariable=self.zoom_var)
        zoom_spinbox.pack(side=tk.LEFT, padx=(5, 0))
        
        ttk.Label(info_frame, text="使用方法:").pack(anchor=tk.W, pady=(0, 5))
        usage_text = tk.Text(info_frame, height=6, width=30, wrap=tk.WORD)
        usage_text.pack(fill=tk.X)
        usage_text.insert(tk.END, "1. 画像を選択ボタンをクリック\n"
                                 "2. 複数の画像を選択可能\n"
                                 "3. 補正したい領域の4つの角を時計回りにクリック\n"
                                 "4. 台形補正実行ボタンをクリック\n"
                                 "5. 補正画像が自動保存されます\n\n"
                                 "※マウスを画像上に移動すると拡大図と十字線が表示されます")
        usage_text.config(state=tk.DISABLED)
        
        # 初期メッセージを表示
        self.show_initial_message()
        
    def show_initial_message(self):
        """初期メッセージを表示"""
        self.canvas.create_text(self.canvas_width//2, self.canvas_height//2, 
                               text="画像を選択してください", 
                               fill='black', font=('Arial', 16))
        
    def on_canvas_configure(self, event):
        """キャンバスサイズが変更された時の処理"""
        self.canvas_width = event.width
        self.canvas_height = event.height
        
        # 画像が読み込まれている場合は再表示
        if self.original_image is not None:
            self.resize_image_for_display()
        
    def select_images(self):
        """画像ファイルを選択"""
        file_types = [
            ('Image files', '*.jpg *.jpeg *.png *.tiff *.tif *.bmp'),
            ('JPEG files', '*.jpg *.jpeg'),
            ('TIFF files', '*.tiff *.tif'),
            ('PNG files', '*.png'),
            ('All files', '*.*')
        ]
        
        files = filedialog.askopenfilenames(
            title="画像ファイルを選択",
            filetypes=file_types
        )
        
        if files:
            self.image_paths = list(files)
            self.current_image_index = 0
            self.update_image_combo()
            self.load_current_image()
            
    def update_image_combo(self):
        """コンボボックスを更新"""
        if self.image_paths:
            file_names = [os.path.basename(path) for path in self.image_paths]
            self.image_combo['values'] = file_names
            self.image_combo.set(file_names[0])
            
    def on_image_selected(self, event):
        """コンボボックスで画像が選択された時"""
        if self.image_paths:
            self.current_image_index = self.image_combo.current()
            self.load_current_image()
            
    def load_current_image(self):
        """現在の画像を読み込み"""
        if not self.image_paths:
            return
            
        image_path = self.image_paths[self.current_image_index]
        
        try:
            # 日本語パスに対応した画像読み込み
            self.original_image = self.imread_unicode(image_path)
            if self.original_image is None:
                messagebox.showerror("エラー", f"画像を読み込めませんでした: {image_path}")
                return
                
            # RGB形式に変換
            self.original_image = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB)
            
            # 表示用に画像をリサイズ
            self.resize_image_for_display()
            
            # 点をクリア
            self.clear_points()
            
            print(f"画像が正常に読み込まれました: {image_path}")
            print(f"画像サイズ: {self.original_image.shape}")
            
        except Exception as e:
            messagebox.showerror("エラー", f"画像読み込みエラー: {str(e)}")
            print(f"詳細エラー: {e}")
            
    def imread_unicode(self, filename):
        """日本語パスに対応した画像読み込み"""
        try:
            # まず通常の方法で試す
            img = cv2.imread(filename, cv2.IMREAD_COLOR)
            if img is not None:
                return img
                
            # 通常の方法で失敗した場合、バイト列として読み込み
            with open(filename, 'rb') as f:
                buf = np.frombuffer(f.read(), np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                return img
                
        except Exception as e:
            print(f"画像読み込みエラー: {e}")
            return None
            
    def imwrite_unicode(self, filename, img):
        """日本語パスに対応した画像保存"""
        try:
            # 拡張子を取得
            ext = os.path.splitext(filename)[1].lower()
            
            # 適切な拡張子を設定
            if ext in ['.tiff', '.tif']:
                encode_param = [cv2.IMWRITE_TIFF_COMPRESSION, 1]
            elif ext in ['.jpg', '.jpeg']:
                encode_param = [cv2.IMWRITE_JPEG_QUALITY, 95]
            elif ext == '.png':
                encode_param = [cv2.IMWRITE_PNG_COMPRESSION, 3]
            else:
                encode_param = []
            
            # 画像をエンコード
            is_success, buf = cv2.imencode(ext, img, encode_param)
            
            if is_success:
                # バイト列として保存
                with open(filename, 'wb') as f:
                    f.write(buf)
                return True
            else:
                return False
                
        except Exception as e:
            print(f"画像保存エラー: {e}")
            return False
            
    def resize_image_for_display(self):
        """表示用に画像をリサイズ"""
        if self.original_image is None:
            return
            
        h, w = self.original_image.shape[:2]
        print(f"元画像サイズ: {w}x{h}")
        print(f"キャンバスサイズ: {self.canvas_width}x{self.canvas_height}")
        
        # キャンバスに合わせてスケーリング（余白を考慮）
        margin = 20  # 余白
        scale_w = (self.canvas_width - margin * 2) / w
        scale_h = (self.canvas_height - margin * 2) / h
        self.scale_factor = min(scale_w, scale_h, 1.0)  # 拡大はしない
        
        new_w = int(w * self.scale_factor)
        new_h = int(h * self.scale_factor)
        
        print(f"表示画像サイズ: {new_w}x{new_h}")
        print(f"スケール: {self.scale_factor}")
        
        # 画像をリサイズ
        self.display_image = cv2.resize(self.original_image, (new_w, new_h))
        
        # PILイメージに変換
        pil_image = Image.fromarray(self.display_image)
        self.canvas_image = ImageTk.PhotoImage(pil_image)
        
        # キャンバスをクリア
        self.canvas.delete("all")
        
        # 画像を中央に配置
        self.image_offset_x = (self.canvas_width - new_w) // 2
        self.image_offset_y = (self.canvas_height - new_h) // 2
        
        print(f"画像オフセット: ({self.image_offset_x}, {self.image_offset_y})")
        
        # 画像を表示
        self.canvas.create_image(self.image_offset_x, self.image_offset_y, 
                                anchor=tk.NW, image=self.canvas_image)
        
        # デバッグ用：画像の境界線を表示
        self.canvas.create_rectangle(self.image_offset_x, self.image_offset_y,
                                    self.image_offset_x + new_w, self.image_offset_y + new_h,
                                    outline='red', width=2)
        
    def on_canvas_click(self, event):
        """キャンバスクリック時の処理"""
        if self.original_image is None:
            messagebox.showwarning("警告", "画像が読み込まれていません。")
            return
            
        if len(self.points) >= 4:
            messagebox.showwarning("警告", "既に4点が選択されています。点をクリアしてから再度選択してください。")
            return
            
        # クリック位置を取得
        x = event.x - self.image_offset_x
        y = event.y - self.image_offset_y
        
        print(f"クリック位置: ({event.x}, {event.y})")
        print(f"画像内位置: ({x}, {y})")
        
        # 画像内のクリックかチェック
        if (x < 0 or y < 0 or 
            x >= self.display_image.shape[1] or y >= self.display_image.shape[0]):
            print("画像外のクリック")
            return
            
        # 元画像での座標に変換
        orig_x = int(x / self.scale_factor)
        orig_y = int(y / self.scale_factor)
        
        print(f"元画像座標: ({orig_x}, {orig_y})")
        
        # 点を追加
        self.points.append((orig_x, orig_y))
        
        # 表示座標での点を描画
        display_x = x + self.image_offset_x
        display_y = y + self.image_offset_y
        
        # 点を描画
        color = ['red', 'green', 'blue', 'yellow'][len(self.points) - 1]
        self.canvas.create_oval(display_x - 5, display_y - 5, display_x + 5, display_y + 5, 
                               fill=color, outline='black', width=2)
        
        # 点番号を表示
        self.canvas.create_text(display_x + 10, display_y - 10, text=str(len(self.points)), 
                               fill='black', font=('Arial', 12, 'bold'))
        
        # 情報パネルを更新
        self.update_points_display()
        
        # 十字線をクリア（点選択後）
        self.clear_crosshair()
        
    def update_points_display(self):
        """選択した点の情報を更新"""
        self.points_text.delete(1.0, tk.END)
        for i, (x, y) in enumerate(self.points):
            self.points_text.insert(tk.END, f"点{i+1}: ({x}, {y})\n")
            
    def clear_points(self):
        """選択した点をクリア"""
        self.points = []
        self.update_points_display()
        
        # 画像を再表示
        if self.original_image is not None:
            self.resize_image_for_display()
        
    def on_canvas_motion(self, event):
        """マウス移動時の処理"""
        if self.original_image is None or self.display_image is None:
            return
            
        # 十字線を削除
        self.clear_crosshair()
        
        # 画像領域内のマウス位置を取得
        x = event.x - self.image_offset_x
        y = event.y - self.image_offset_y
        
        # 画像内かチェック
        if (x < 0 or y < 0 or 
            x >= self.display_image.shape[1] or y >= self.display_image.shape[0]):
            # 画像外の場合は拡大図をクリア
            self.clear_zoom_view()
            return
            
        # 十字線を描画
        self.draw_crosshair(event.x, event.y)
        
        # 拡大図を更新
        self.update_zoom_view(x, y)
        
    def on_canvas_leave(self, event):
        """マウスがキャンバスを離れた時の処理"""
        self.clear_crosshair()
        self.clear_zoom_view()
        
    def draw_crosshair(self, x, y):
        """十字線を描画"""
        # 縦線
        line1 = self.canvas.create_line(x, 0, x, self.canvas_height, fill='red', width=1, dash=(5, 5))
        # 横線
        line2 = self.canvas.create_line(0, y, self.canvas_width, y, fill='red', width=1, dash=(5, 5))
        
        self.crosshair_lines = [line1, line2]
        
    def clear_crosshair(self):
        """十字線を削除"""
        for line_id in self.crosshair_lines:
            self.canvas.delete(line_id)
        self.crosshair_lines = []
        
    def clear_zoom_view(self):
        """拡大図をクリア"""
        if self.zoom_canvas:
            self.zoom_canvas.delete("all")
            self.zoom_canvas.create_text(100, 100, text="拡大図", fill='gray', font=('Arial', 12))
        
    def update_zoom_view(self, x, y):
        """拡大図を更新"""
        if self.zoom_canvas is None:
            return
            
        try:
            # 拡大倍率を取得
            zoom_factor = float(self.zoom_var.get())
            
            # 元画像での座標に変換
            orig_x = int(x / self.scale_factor)
            orig_y = int(y / self.scale_factor)
            
            # 拡大表示する領域のサイズ（元画像でのピクセル数）
            half_size = self.zoom_size // 2
            
            # 元画像から拡大領域を切り出し
            y1 = max(0, orig_y - half_size)
            y2 = min(self.original_image.shape[0], orig_y + half_size)
            x1 = max(0, orig_x - half_size)
            x2 = min(self.original_image.shape[1], orig_x + half_size)
            
            zoom_region = self.original_image[y1:y2, x1:x2]
            
            if zoom_region.size == 0:
                return
                
            # 拡大
            new_height = int(zoom_region.shape[0] * zoom_factor)
            new_width = int(zoom_region.shape[1] * zoom_factor)
            
            if new_height > 0 and new_width > 0:
                zoomed_image = cv2.resize(zoom_region, (new_width, new_height), interpolation=cv2.INTER_NEAREST)
                
                # PILイメージに変換
                pil_zoom = Image.fromarray(zoomed_image)
                
                # 拡大図キャンバスのサイズに合わせて調整
                canvas_size = 200
                if new_width > canvas_size or new_height > canvas_size:
                    # キャンバスに収まるようにリサイズ
                    scale = min(canvas_size / new_width, canvas_size / new_height)
                    display_width = int(new_width * scale)
                    display_height = int(new_height * scale)
                    zoomed_image = cv2.resize(zoomed_image, (display_width, display_height), interpolation=cv2.INTER_NEAREST)
                    pil_zoom = Image.fromarray(zoomed_image)
                
                self.zoom_photo = ImageTk.PhotoImage(pil_zoom)
                
                # 拡大図キャンバスを更新
                self.zoom_canvas.delete("all")
                
                # 中央に配置
                center_x = 100
                center_y = 100
                
                self.zoom_canvas.create_image(center_x, center_y, image=self.zoom_photo)
                
                # 中心に十字線を描画
                self.zoom_canvas.create_line(center_x - 15, center_y, center_x + 15, center_y, 
                                           fill='red', width=2)
                self.zoom_canvas.create_line(center_x, center_y - 15, center_x, center_y + 15, 
                                           fill='red', width=2)
                
                # 座標情報を表示
                coord_text = f"({orig_x}, {orig_y})"
                self.zoom_canvas.create_text(center_x, 185, text=coord_text, 
                                           fill='blue', font=('Arial', 9))
                
                # 拡大倍率を表示
                zoom_text = f"×{zoom_factor}"
                self.zoom_canvas.create_text(center_x, 15, text=zoom_text, 
                                           fill='green', font=('Arial', 9))
                    
        except Exception as e:
            print(f"拡大図更新エラー: {e}")
            self.clear_zoom_view()
            
    def apply_correction(self):
        """台形補正を実行"""
        if self.original_image is None:
            messagebox.showerror("エラー", "画像が読み込まれていません。")
            return
            
        if len(self.points) != 4:
            messagebox.showerror("エラー", "4つの点を選択してください。")
            return
            
        try:
            # 4点の座標を取得
            src_points = np.array(self.points, dtype=np.float32)
            
            # 出力画像のサイズを決定（正方形）
            # 4点から最大の距離を計算
            distances = []
            for i in range(4):
                for j in range(i+1, 4):
                    dist = np.sqrt((src_points[i][0] - src_points[j][0])**2 + 
                                  (src_points[i][1] - src_points[j][1])**2)
                    distances.append(dist)
            
            max_distance = int(max(distances))
            
            # 出力画像の4点（正方形）
            dst_points = np.array([
                [0, 0],
                [max_distance, 0],
                [max_distance, max_distance],
                [0, max_distance]
            ], dtype=np.float32)
            
            # 透視変換行列を計算
            matrix = cv2.getPerspectiveTransform(src_points, dst_points)
            
            # 透視変換を適用
            corrected_image = cv2.warpPerspective(self.original_image, matrix, 
                                                 (max_distance, max_distance))
            
            # 保存用にBGRに変換
            corrected_bgr = cv2.cvtColor(corrected_image, cv2.COLOR_RGB2BGR)
            
            # 保存ファイル名を生成
            original_path = self.image_paths[self.current_image_index]
            base_name = os.path.splitext(original_path)[0]
            output_path = f"{base_name}_squared.tiff"
            
            # 画像を保存（日本語パス対応）
            success = self.imwrite_unicode(output_path, corrected_bgr)
            
            if success:
                messagebox.showinfo("完了", f"台形補正が完了しました。\n保存先: {output_path}")
            else:
                messagebox.showerror("エラー", f"画像の保存に失敗しました: {output_path}")
            
        except Exception as e:
            messagebox.showerror("エラー", f"台形補正中にエラーが発生しました: {str(e)}")

def main():
    root = tk.Tk()
    app = TrapezoidCorrection(root)
    root.mainloop()

if __name__ == "__main__":
    main()