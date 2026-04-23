#Encryption device
import tkinter as tk

from tkinter import messagebox, filedialog
import random
import string
import base64
from PIL import Image
import os

# ── Cipher Core ───────────────────────────────────────────────────────────────
#
#  How it works:
#    Every plain character is mapped to a unique 2-symbol token built from
#    the full set of special characters:  ! @ # $ % ^ & * ( ) - _ = + [ ] { }
#    | ; : ' , . < > ? / ` ~ \ "
#
#    Tokens are separated by chr(1) — a non-printable byte that never appears
#    in user text or in any token, so splitting is always unambiguous.
#
#    The mapping is built once with a fixed random seed (42) so both sides
#    produce identical results with no shared key required.
# ─────────────────────────────────────────────────────────────────────────────

SPECIALS = list('!@#$%^&*()-_=+[]{}|;:\',./<>`~\\"')

# Full supported character set (printable ASCII minus duplicates)
_raw = (string.ascii_lowercase + string.ascii_uppercase +
        string.digits + " " + string.punctuation)
_seen: set = set()
CHARSET = [c for c in _raw if not (c in _seen or _seen.add(c))]

# Build all 2-char tokens from SPECIALS × SPECIALS, shuffle deterministically
_pool = [a + b for a in SPECIALS for b in SPECIALS]   # 1024 tokens
random.seed(42)
random.shuffle(_pool)

ENC_MAP: dict[str, str] = {}   # plain char  → token
DEC_MAP: dict[str, str] = {}   # token       → plain char
for _i, _ch in enumerate(CHARSET):
    _tok = _pool[_i]
    ENC_MAP[_ch] = _tok
    DEC_MAP[_tok] = _ch

SEP = chr(1)   # non-printable separator — invisible in the output


def encrypt(plain: str) -> str:
    return SEP.join(ENC_MAP.get(ch, "??") for ch in plain)


def decrypt(cipher: str) -> str:
    return "".join(DEC_MAP.get(tok, "?") for tok in cipher.split(SEP))


# ── Image Encryption/Decryption ───────────────────────────────────────────────
#
#  Image encryption (Filename cipher + RGB data):
#    - Encrypt original filename using the symbol-pair cipher
#    - Extract RGB values from pixels as base64 (compact)
#    - Save as WHITE image with: encrypted_filename_[BASE64_RGB_DATA].png
#    - Decryption decodes filename back + restores colors from data
# ─────────────────────────────────────────────────────────────────────────────


def encrypt_image(input_path: str, output_path: str) -> dict:
    """
    Encrypt image: uses hash ID + stores encrypted filename in .meta file.
    
    Args:
        input_path: Path to input image
        output_path: Path to save encrypted (white) image
    
    Returns:
        Dictionary with status info
    """
    try:
        # Load and convert to RGB
        img = Image.open(input_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Get image info
        width, height = img.size
        total_pixels = width * height
        
        # Extract RGB data from all pixels
        pixels = img.load()
        rgb_bytes = bytearray()
        
        for y in range(height):
            for x in range(width):
                r, g, b = pixels[x, y]
                rgb_bytes.append(r)
                rgb_bytes.append(g)
                rgb_bytes.append(b)
        
        # Encode RGB as base64 (compact)
        rgb_base64 = base64.b64encode(rgb_bytes).decode('ascii')
        
        # Create white image (visual encryption)
        white_img = Image.new('RGB', (width, height), color='white')
        
        # Get original filename and encrypt it using cipher
        original_filename = os.path.splitext(os.path.basename(input_path))[0]
        encrypted_filename_cipher = encrypt(original_filename)
        
        output_dir = os.path.dirname(output_path)
        
        # Create SHORT filename with just hash + dimensions (avoids filesystem limit)
        import hashlib
        hash_id = hashlib.md5(encrypted_filename_cipher.encode()).hexdigest()[:8]
        short_filename = f"encrypted_{hash_id}_[{width}x{height}].png"
        final_output_path = os.path.join(output_dir, short_filename)
        
        # Save WHITE image with short filename
        white_img.save(final_output_path)
        
        # Store METADATA: encrypted filename + RGB data in .meta file
        meta_file = final_output_path + ".meta"
        with open(meta_file, 'w') as f:
            f.write(f"ORIGINAL:{original_filename}\n")
            f.write(f"ENCRYPTED:{encrypted_filename_cipher}\n")
            f.write(f"RGB_BASE64:{rgb_base64}\n")
        
        output_size = os.path.getsize(final_output_path) / 1024
        
        return {
            'status': 'success',
            'filename': short_filename,
            'original': original_filename,
            'encrypted_name': encrypted_filename_cipher[:80] + "..." if len(encrypted_filename_cipher) > 80 else encrypted_filename_cipher,
            'dimensions': f"{width} × {height}",
            'pixels': total_pixels,
            'size_kb': f"{output_size:.2f}",
            'message': f"✓ Image encrypted (white + metadata)",
            'actual_path': final_output_path
        }
    
    except FileNotFoundError:
        raise ValueError(f"Image file not found: {input_path}")
    except Exception as e:
        raise ValueError(f"Encryption error: {str(e)}")


def decrypt_image(input_path: str, output_path: str) -> dict:
    """
    Decrypt image: reads metadata file + restore colors from RGB data.
    
    Args:
        input_path: Path to encrypted image
        output_path: Path to save decrypted image
    
    Returns:
        Dictionary with status info
    """
    try:
        # Load encrypted image
        img = Image.open(input_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        width, height = img.size
        total_pixels = width * height
        
        # Read metadata file
        meta_file = input_path + ".meta"
        if not os.path.exists(meta_file):
            raise ValueError("Metadata file not found (.meta file) - cannot decrypt without it!")
        
        original_filename = None
        encrypted_name = None
        rgb_base64 = None
        
        with open(meta_file, 'r') as f:
            for line in f:
                if line.startswith("ORIGINAL:"):
                    original_filename = line.replace("ORIGINAL:", "").strip()
                elif line.startswith("ENCRYPTED:"):
                    encrypted_name = line.replace("ENCRYPTED:", "").strip()
                elif line.startswith("RGB_BASE64:"):
                    rgb_base64 = line.replace("RGB_BASE64:", "").strip()
        
        if not original_filename or not rgb_base64:
            raise ValueError("Invalid metadata file format")
        
        # Decode base64 back to bytes
        rgb_bytes = base64.b64decode(rgb_base64)
        
        # Reconstruct image with original colors
        reconstructed = Image.new('RGB', (width, height))
        pixels = reconstructed.load()
        
        idx = 0
        for y in range(height):
            for x in range(width):
                if idx + 2 < len(rgb_bytes):
                    r = rgb_bytes[idx]
                    g = rgb_bytes[idx + 1]
                    b = rgb_bytes[idx + 2]
                    pixels[x, y] = (r, g, b)
                    idx += 3
        
        # Save with original filename
        output_dir = os.path.dirname(output_path)
        final_output_path = os.path.join(output_dir, f"{original_filename}_restored.png")
        reconstructed.save(final_output_path)
        
        output_size = os.path.getsize(final_output_path) / 1024
        output_filename = os.path.basename(final_output_path)
        
        return {
            'status': 'success',
            'filename': output_filename,
            'original': original_filename,
            'dimensions': f"{width} × {height}",
            'pixels': total_pixels,
            'size_kb': f"{output_size:.2f}",
            'message': f"✓ Image decrypted (filename & colors restored)",
            'actual_path': final_output_path
        }
    
    except FileNotFoundError:
        raise ValueError(f"Encrypted image file not found: {input_path}")
    except Exception as e:
        raise ValueError(f"Decryption error: {str(e)}")



# ── GUI ───────────────────────────────────────────────────────────────────────

class CipherApp(tk.Tk):
    BG    = "#0f0f1a"
    PANEL = "#1a1a2e"
    BORD  = "#2a2a48"
    AE    = "#a78bfa"   # violet  — encrypt accent
    AD    = "#34d399"   # emerald — decrypt accent
    FG    = "#e2e8f0"
    MUTED = "#64748b"
    EBKG  = "#0d0d1a"
    BFKG  = "#0d0d1a"

    def __init__(self):
        super().__init__()
        self.title("Cipher — Full Symbol Encryption + Image Encryption")
        self.resizable(False, False)
        self.configure(bg=self.BG)
        self.img_result_text = None  # Will hold image result display
        self._build()

    # ── layout ────────────────────────────────────────────────────────────────

    def _build(self):
        root = tk.Frame(self, bg=self.BG, padx=22, pady=20)
        root.pack()

        # ── header ──
        tk.Label(root, text="⬡  C I P H E R",
                 bg=self.BG, fg=self.AE,
                 font=("Consolas", 22, "bold")).grid(
            row=0, column=0, columnspan=3, pady=(0, 3))
        tk.Label(root,
                 text=f"every character → unique symbol pair  ·  "
                      f"{len(SPECIALS)} special chars  ·  {len(ENC_MAP)} mappings",
                 bg=self.BG, fg=self.MUTED,
                 font=("Consolas", 10)).grid(
            row=1, column=0, columnspan=3, pady=(0, 16))

        # ── encrypt column ──
        self._tag(root, "ENCRYPT", self.AE, 2, 0)
        self.enc_in  = self._box(root, 3, 0)
        self._btn(root, "ENCRYPT  →", self._do_encrypt, self.AE, 4, 0)
        self._tag(root, "ENCRYPTED OUTPUT", self.AE, 5, 0)
        self.enc_out = self._box(root, 6, 0, locked=True, fg=self.AE)
        self._copybtn(root, lambda: self.enc_out.get("1.0","end-1c"), 7, 0)

        # ── divider ──
        tk.Frame(root, bg=self.BORD, width=1).grid(
            row=2, column=1, rowspan=6, padx=16, sticky="ns")

        # ── decrypt column ──
        self._tag(root, "DECRYPT", self.AD, 2, 2)
        self.dec_in  = self._box(root, 3, 2, fg=self.AE)
        self._btn(root, "←  DECRYPT", self._do_decrypt, self.AD, 4, 2)
        self._tag(root, "DECRYPTED OUTPUT", self.AD, 5, 2)
        self.dec_out = self._box(root, 6, 2, locked=True)
        self._copybtn(root, lambda: self.dec_out.get("1.0","end-1c"), 7, 2)

        # ── status bar ──
        self.status = tk.StringVar(value="Ready.")
        tk.Label(root, textvariable=self.status,
                 bg=self.BG, fg=self.MUTED,
                 font=("Consolas", 10), anchor="w").grid(
            row=8, column=0, columnspan=3,
            pady=(12, 0), sticky="ew")

        # ── separator ──
        tk.Frame(root, bg=self.BORD, height=1).grid(
            row=9, column=0, columnspan=3, sticky="ew", pady=16)

        # ── image encryption header ──
        tk.Label(root, text="📷  IMAGE ENCRYPTION",
                 bg=self.BG, fg=self.AE,
                 font=("Consolas", 14, "bold")).grid(
            row=10, column=0, columnspan=3, pady=(0, 10))

        # ── image buttons (side by side) ──
        img_button_frame = tk.Frame(root, bg=self.BG)
        img_button_frame.grid(row=11, column=0, columnspan=3, sticky="ew")
        img_button_frame.columnconfigure(0, weight=1)
        img_button_frame.columnconfigure(1, weight=1)

        tk.Button(img_button_frame, text="🔐  Encrypt Image", command=self._do_encrypt_image,
                  bg=self.AE, fg=self.BFKG,
                  activebackground=self.AE, activeforeground=self.BFKG,
                  font=("Consolas", 11, "bold"),
                  relief="flat", cursor="hand2",
                  pady=8, bd=0).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        tk.Button(img_button_frame, text="🔓  Decrypt Image", command=self._do_decrypt_image,
                  bg=self.AD, fg=self.BFKG,
                  activebackground=self.AD, activeforeground=self.BFKG,
                  font=("Consolas", 11, "bold"),
                  relief="flat", cursor="hand2",
                  pady=8, bd=0).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        # ── image result display ──
        tk.Label(root, text="RESULT",
                 bg=self.BG, fg=self.AE,
                 font=("Consolas", 11, "bold")).grid(
            row=12, column=0, columnspan=3, sticky="w", pady=(12, 2))
        
        # Image result text box
        border = tk.Frame(root, bg=self.BORD, padx=1, pady=1)
        border.grid(row=13, column=0, columnspan=3, sticky="ew")
        self.img_result_text = tk.Text(border, height=5, width=90,
                    bg=self.EBKG, fg=self.AE,
                    insertbackground=self.FG,
                    selectbackground=self.BORD,
                    selectforeground=self.FG,
                    relief="flat", bd=6,
                    font=("Consolas", 10), wrap="word")
        self.img_result_text.bind("<Key>", lambda e: "break")  # Read-only
        self.img_result_text.pack()

    # ── widget helpers ────────────────────────────────────────────────────────

    def _tag(self, p, text, color, row, col):
        tk.Label(p, text=text, bg=self.BG, fg=color,
                 font=("Consolas", 11, "bold")).grid(
            row=row, column=col, sticky="w", pady=(4, 2))

    def _box(self, p, row, col, height=7, locked=False, fg=None):
        border = tk.Frame(p, bg=self.BORD, padx=1, pady=1)
        border.grid(row=row, column=col, sticky="ew")
        t = tk.Text(border, height=height, width=40,
                    bg=self.EBKG, fg=fg or self.FG,
                    insertbackground=self.FG,
                    selectbackground=self.BORD,
                    selectforeground=self.FG,
                    relief="flat", bd=6,
                    font=("Consolas", 11), wrap="word")
        if locked:
            t.bind("<Key>", lambda e: "break")
        t.pack()
        return t

    def _btn(self, p, text, cmd, color, row, col):
        tk.Button(p, text=text, command=cmd,
                  bg=color, fg=self.BFKG,
                  activebackground=color, activeforeground=self.BFKG,
                  font=("Consolas", 11, "bold"),
                  relief="flat", cursor="hand2",
                  pady=8, bd=0).grid(
            row=row, column=col, sticky="ew", pady=6)

    def _copybtn(self, p, getter, row, col):
        def do():
            txt = getter().strip()
            if txt:
                self.clipboard_clear()
                self.clipboard_append(txt)
                self.status.set("Copied to clipboard ✓")
        tk.Button(p, text="⎘  copy result", command=do,
                  bg=self.BG, fg=self.MUTED,
                  activebackground=self.BG, activeforeground=self.FG,
                  font=("Consolas", 9), relief="flat",
                  cursor="hand2", bd=0).grid(
            row=row, column=col, sticky="w")

    # ── actions ───────────────────────────────────────────────────────────────

    def _write(self, widget, text):
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)

    def _do_encrypt(self):
        msg = self.enc_in.get("1.0", "end-1c")
        if not msg.strip():
            messagebox.showwarning("Empty input", "Type a message to encrypt.")
            return
        out = encrypt(msg)
        self._write(self.enc_out, out)
        self.status.set(
            f"Encrypted {len(msg)} chars  →  "
            f"{len(msg) * 3 - 1} cipher symbols  |  paste the output to decrypt panel"
        )

    def _do_decrypt(self):
        msg = self.dec_in.get("1.0", "end-1c").strip()
        if not msg:
            messagebox.showwarning("Empty input", "Paste encrypted text to decrypt.")
            return
        out = decrypt(msg)
        self._write(self.dec_out, out)
        self.status.set(f"Decrypted  →  {len(out)} characters recovered.")

    def _do_encrypt_image(self):
        """Handle image encryption."""
        input_path = filedialog.askopenfilename(
            title="Select image to encrypt",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"),
                      ("All files", "*.*")]
        )
        
        if not input_path:
            return
        
        # Auto-generate output filename
        input_dir = os.path.dirname(input_path)
        input_name = os.path.splitext(os.path.basename(input_path))[0]
        
        output_path = filedialog.asksaveasfilename(
            title="Save encrypted image",
            initialfile=f"{input_name}_encrypted.png",
            initialdir=input_dir,
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("JPEG files", "*.jpg"), ("All files", "*.*")]
        )
        
        if not output_path:
            return
        
        try:
            result = encrypt_image(input_path, output_path)
            # Display detailed result
            self._display_image_result(result, is_encrypt=True)
            self.status.set(result['message'])
            # Show the system
            messagebox.showinfo("✓ Encryption Complete", 
                f"Original image: {result['original']}.png\n\n"
                f"Encrypted as:   {result['filename']}\n"
                f"(with hidden filename: {result['encrypted_name']}...)\n\n"
                f"Two files created:\n"
                f"  • {result['filename']} (WHITE image)\n"
                f"  • {result['filename']}.meta (encryption data)\n\n"
                f"Keep both files together to decrypt!")
        except ValueError as e:
            messagebox.showerror("Encryption Error", str(e))
            self.status.set("Image encryption failed.")
            self._write_image_result(f"❌ Error: {str(e)}")

    def _do_decrypt_image(self):
        """Handle image decryption."""
        input_path = filedialog.askopenfilename(
            title="Select encrypted image (the .png file)",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"),
                      ("All files", "*.*")]
        )
        
        if not input_path:
            return
        
        input_dir = os.path.dirname(input_path)
        
        output_path = filedialog.asksaveasfilename(
            title="Save decrypted image",
            initialfile="decrypted.png",
            initialdir=input_dir,
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("JPEG files", "*.jpg"), ("All files", "*.*")]
        )
        
        if not output_path:
            return
        
        try:
            result = decrypt_image(input_path, output_path)
            # Display detailed result
            self._display_image_result(result, is_encrypt=False)
            self.status.set(result['message'])
            messagebox.showinfo("✓ Decryption Complete",
                f"Original name decoded:  {result['original']}\n\n"
                f"Colors restored from encrypted data!\n\n"
                f"Saved as: {result['original']}_restored.png\n\n"
                f"Image is now identical to original!")
        except ValueError as e:
            messagebox.showerror("Decryption Error", str(e))
            self.status.set("Image decryption failed.")
            self._write_image_result(f"❌ Error: {str(e)}")

    def _display_image_result(self, result_dict: dict, is_encrypt: bool):
        """Display formatted image result in result panel."""
        if is_encrypt:
            output = f"""{result_dict['message']}

Original name:    {result_dict['original']}.png
Short filename:   {result_dict['filename']}
Encrypted name:   {result_dict['encrypted_name']}
Dimensions:       {result_dict['dimensions']}
Total pixels:     {result_dict['pixels']:,}
File size:        {result_dict['size_kb']} KB

Note: Full encryption data stored in .meta file!
Status:           ✓ Success"""
        else:
            output = f"""{result_dict['message']}

Restored name:    {result_dict['original']}_restored.png
Original name:    {result_dict['original']}.png
Dimensions:       {result_dict['dimensions']}
Total pixels:     {result_dict['pixels']:,}
File size:        {result_dict['size_kb']} KB
Status:           ✓ Success"""
        
        self._write_image_result(output)

    def _write_image_result(self, text: str):
        """Write text to image result display."""
        self.img_result_text.config(state="normal")
        self.img_result_text.delete("1.0", "end")
        self.img_result_text.insert("1.0", text)
        self.img_result_text.config(state="disabled")


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = CipherApp()
    app.mainloop()
