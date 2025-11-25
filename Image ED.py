import numpy as np
from PIL import Image, ImageTk, ImageDraw
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, PhotoImage
from pathlib import Path
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import io
import random
import os
from PIL.PngImagePlugin import PngInfo

class ImageEncryptor:
    def __init__(self, password=None):
        self.block_size = 8  # Size of blocks for visual scrambling
        self.original_image_shape = None
        self.original_image_format = None
        self.set_password(password if password else b"SecureEncryptionKey123")

    def set_password(self, password):
        """Set encryption key based on password"""
        if isinstance(password, str):
            password = password.encode()
        # Generate a unique salt for each instance
        self.salt = os.urandom(16)
        # Create a new KDF instance each time
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        self.fernet = Fernet(key)
        
        # Create a new KDF instance for the seed
        seed_kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt,
            iterations=100000,
        )
        # Use password to seed the random number generator
        self.seed = int.from_bytes(seed_kdf.derive(password)[:4], 'big')

    def apply_pixel_transformation(self, img_array, inverse=False):
        """Apply or reverse pixel-level transformations"""
        height, width = img_array.shape[:2]
        channels = img_array.shape[2] if len(img_array.shape) > 2 else 1
        
        # Convert to float for calculations
        img_float = img_array.astype(np.float32)
        
        # Generate transformation parameters based on password seed
        np.random.seed(self.seed)
        channel_shifts = np.random.uniform(-0.2, 0.2, channels)
        pixel_noise = np.random.uniform(-10, 10, (height, width, channels))
        
        if not inverse:
            # Apply transformations
            img_float += pixel_noise
            for c in range(channels):
                img_float[:,:,c] *= (1 + channel_shifts[c])
        else:
            # Reverse transformations
            for c in range(channels):
                img_float[:,:,c] /= (1 + channel_shifts[c])
            img_float -= pixel_noise
        
        # Ensure values are in valid range
        img_float = np.clip(img_float, 0, 255)
        return img_float.astype(np.uint8)

    def scramble_image(self, img_array):
        """Visually scramble the image using block-based shuffling and pixel transformations"""
        height, width = img_array.shape[:2]
        channels = img_array.shape[2] if len(img_array.shape) > 2 else 1
        
        # Apply pixel-level transformations first
        transformed = self.apply_pixel_transformation(img_array)
        
        # Create blocks for shuffling
        blocks_h = height // self.block_size
        blocks_w = width // self.block_size
        
        # Generate random indices for shuffling based on password seed
        np.random.seed(self.seed)
        indices = np.random.permutation(blocks_h * blocks_w)
        
        # Create additional random transformations for each block
        block_rotations = np.random.randint(0, 4, size=blocks_h * blocks_w)  # 0-3 for 90° rotations
        block_flips = np.random.randint(0, 2, size=(blocks_h * blocks_w, 2))  # Horizontal and vertical flips
        
        # Create output array
        scrambled = np.zeros_like(img_array)
        
        # Shuffle and transform blocks
        for i in range(blocks_h * blocks_w):
            src_h = (i // blocks_w) * self.block_size
            src_w = (i % blocks_w) * self.block_size
            
            dst_h = (indices[i] // blocks_w) * self.block_size
            dst_w = (indices[i] % blocks_w) * self.block_size
            
            block = transformed[src_h:src_h+self.block_size, src_w:src_w+self.block_size].copy()
            
            # Apply block transformations
            if block_flips[i][0]:
                block = np.flipud(block)
            if block_flips[i][1]:
                block = np.fliplr(block)
            block = np.rot90(block, block_rotations[i])
            
            scrambled[dst_h:dst_h+self.block_size, dst_w:dst_w+self.block_size] = block
        
        return scrambled

    def unscramble_image(self, scrambled_array):
        """Reverse the visual scrambling process"""
        height, width = scrambled_array.shape[:2]
        channels = scrambled_array.shape[2] if len(scrambled_array.shape) > 2 else 1
        
        # Create blocks for unshuffling
        blocks_h = height // self.block_size
        blocks_w = width // self.block_size
        
        # Generate same random indices and transformations using password seed
        np.random.seed(self.seed)
        indices = np.random.permutation(blocks_h * blocks_w)
        block_rotations = np.random.randint(0, 4, size=blocks_h * blocks_w)
        block_flips = np.random.randint(0, 2, size=(blocks_h * blocks_w, 2))
        
        # Create reverse mapping
        reverse_indices = np.zeros_like(indices)
        for i, idx in enumerate(indices):
            reverse_indices[idx] = i
        
        # Create output array
        result = np.zeros_like(scrambled_array)
        
        # Unshuffle and reverse transform blocks
        for i in range(blocks_h * blocks_w):
            src_h = (i // blocks_w) * self.block_size
            src_w = (i % blocks_w) * self.block_size
            
            dst_h = (reverse_indices[i] // blocks_w) * self.block_size
            dst_w = (reverse_indices[i] % blocks_w) * self.block_size
            
            block = scrambled_array[src_h:src_h+self.block_size, src_w:src_w+self.block_size].copy()
            
            # Reverse block transformations
            block = np.rot90(block, -block_rotations[i])
            if block_flips[i][1]:
                block = np.fliplr(block)
            if block_flips[i][0]:
                block = np.flipud(block)
            
            result[dst_h:dst_h+self.block_size, dst_w:dst_w+self.block_size] = block
        
        # Reverse pixel-level transformations
        result = self.apply_pixel_transformation(result, inverse=True)
        
        return result

    def encrypt_image(self, image_path, save_path):
        """Encrypt an image using visual scrambling and password protection"""
        try:
            # Open and process image
            img = Image.open(image_path)
            self.original_image_format = img.format or 'PNG'
            img_array = np.array(img)
            self.original_image_shape = img_array.shape
            
            # Apply visual scrambling
            scrambled = self.scramble_image(img_array)
            
            # Save scrambled image with metadata
            scrambled_img = Image.fromarray(scrambled.astype(np.uint8))
            metadata = PngInfo()
            metadata.add_text("Encrypted", "true")
            # Store salt in metadata for decryption
            metadata.add_text("Salt", base64.b64encode(self.salt).decode('utf-8'))
            scrambled_img.save(save_path, format=self.original_image_format, pnginfo=metadata)
            
            return scrambled_img
            
        except Exception as e:
            raise Exception(f"Encryption error: {str(e)}")

    def decrypt_image(self, image_path, save_path, password=None):
        """Decrypt an image using the provided password"""
        try:
            # Read scrambled image
            img = Image.open(image_path)
            
            # Extract salt from metadata if available
            if "Salt" in img.info:
                self.salt = base64.b64decode(img.info["Salt"])
                if password:
                    self.set_password(password)
            
            scrambled_array = np.array(img)
            
            # Unscramble the image
            unscrambled = self.unscramble_image(scrambled_array)
            
            # Save unscrambled image
            unscrambled_img = Image.fromarray(unscrambled.astype(np.uint8))
            unscrambled_img.save(save_path, format=self.original_image_format)
            
            return unscrambled_img
            
        except Exception as e:
            raise Exception(f"Decryption error: {str(e)}")

class ModernGUI:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("CryptoImage - Secure Image Encryption")
        self.window.geometry("1000x800")
        self.window.configure(bg="#f0f0f0")
        
        # Set application icon
        try:
            # If you have an icon file, you can use it here
            # self.window.iconphoto(True, PhotoImage(file="lock_icon.png"))
            pass
        except:
            pass
            
        self.encryptor = ImageEncryptor()
        
        # Create variables
        self.rounds_var = tk.IntVar(value=3)
        self.original_image_path = None
        self.processed_image_path = None
        self.last_used_rounds = None  # Store the rounds used for encryption
        self.is_encrypted = False  # Track if current image is encrypted
        
        # Create main container
        self.main_container = ttk.Frame(self.window)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(self.main_container)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create tabs
        self.encryption_tab = ttk.Frame(self.notebook)
        self.settings_tab = ttk.Frame(self.notebook)
        self.about_tab = ttk.Frame(self.notebook)
        
        # Add tabs to notebook
        self.notebook.add(self.encryption_tab, text="Encryption/Decryption")
        self.notebook.add(self.settings_tab, text="Settings")
        self.notebook.add(self.about_tab, text="About")
        
        # Create content for encryption tab
        self.create_control_panel(self.encryption_tab)
        self.create_image_display(self.encryption_tab)
        
        # Create content for settings tab
        self.create_settings_panel(self.settings_tab)
        
        # Create content for about tab
        self.create_about_panel(self.about_tab)
        
        # Configure style
        self.setup_styles()
        
    def setup_styles(self):
        # Configure ttk styles
        style = ttk.Style()
        style.configure("TFrame", background="#f0f0f0")
        style.configure("Header.TLabel", font=("Arial", 16, "bold"), background="#f0f0f0")
        style.configure("TButton", font=("Arial", 11), padding=8)
        style.configure("Action.TButton", font=("Arial", 12, "bold"), padding=10)
        style.configure("TScale", background="#f0f0f0")
        style.configure("Status.TLabel", background="#e0e0e0", padding=5)
        style.configure("Encrypted.TLabel", foreground="red", font=("Arial", 10, "bold"))
        style.configure("Decrypted.TLabel", foreground="green", font=("Arial", 10))
        
    def create_settings_panel(self, parent):
        """Create the settings panel"""
        settings_frame = ttk.LabelFrame(parent, text="Settings", padding="10")
        settings_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Encryption rounds settings
        rounds_frame = ttk.Frame(settings_frame)
        rounds_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(rounds_frame, text="Default Encryption Rounds:").pack(side=tk.LEFT)
        self.rounds_var = tk.StringVar(value="3")
        rounds_spinbox = ttk.Spinbox(rounds_frame, from_=1, to=10, width=5,
                                   textvariable=self.rounds_var)
        rounds_spinbox.pack(side=tk.LEFT, padx=5)
        
        # Block size settings
        block_frame = ttk.Frame(settings_frame)
        block_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(block_frame, text="Block Size:").pack(side=tk.LEFT)
        self.block_size_var = tk.StringVar(value="8")
        block_spinbox = ttk.Spinbox(block_frame, from_=4, to=32, width=5,
                                  textvariable=self.block_size_var)
        block_spinbox.pack(side=tk.LEFT, padx=5)
        
        # Save settings button
        ttk.Button(settings_frame, text="Save Settings",
                  command=self.save_settings).pack(pady=10)
        
    def create_about_panel(self, parent):
        """Create the about panel"""
        about_frame = ttk.LabelFrame(parent, text="About", padding="10")
        about_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        about_text = """Image Encryption Tool v1.0
        
This tool allows you to:
• Encrypt images using block-based visual scrambling
• Decrypt previously encrypted images
• Adjust encryption settings
• Detect encrypted vs original images

How to use:
1. Select an image using the 'Select Image' button
2. Choose to encrypt or decrypt the image
3. Adjust rounds of encryption in settings if needed
4. Use the manual override buttons if detection is incorrect

Created by: Your Name
"""
        about_label = ttk.Label(about_frame, text=about_text, justify=tk.LEFT)
        about_label.pack(padx=10, pady=10)
        
    def save_settings(self):
        """Save the current settings"""
        try:
            rounds = int(self.rounds_var.get())
            block_size = int(self.block_size_var.get())
            
            if 1 <= rounds <= 10 and 4 <= block_size <= 32:
                self.encryptor.block_size = block_size
                messagebox.showinfo("Success", "Settings saved successfully!")
            else:
                messagebox.showerror("Error", "Invalid settings values!")
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers!")

    def create_control_panel(self, parent):
        """Create the control panel section"""
        control_frame = ttk.LabelFrame(parent, text="Control Panel", padding="10")
        control_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Encryption strength slider
        strength_frame = ttk.Frame(control_frame)
        strength_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(strength_frame, text="Encryption Strength (Rounds):").pack(side=tk.LEFT)
        self.rounds_var = tk.StringVar(value="3")
        rounds_scale = ttk.Scale(strength_frame, from_=1, to=10, orient=tk.HORIZONTAL,
                               variable=self.rounds_var, command=self.update_rounds_label)
        rounds_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        self.current_rounds_label = ttk.Label(strength_frame, text="Current: 3 rounds")
        self.current_rounds_label.pack(side=tk.LEFT)
        
        self.last_rounds_label = ttk.Label(strength_frame, text="Last used: -")
        self.last_rounds_label.pack(side=tk.LEFT, padx=5)
        
        # Action buttons
        actions_frame = ttk.Frame(control_frame)
        actions_frame.pack(fill=tk.X, pady=5)
        
        self.select_btn = ttk.Button(actions_frame, text="Select Image",
                                   command=self.select_image)
        self.select_btn.pack(side=tk.LEFT, padx=5)
        
        self.encrypt_btn = ttk.Button(actions_frame, text="Encrypt Image",
                                    command=self.encrypt_file, state=tk.DISABLED)
        self.encrypt_btn.pack(side=tk.LEFT, padx=5)
        
        self.decrypt_btn = ttk.Button(actions_frame, text="Decrypt Image",
                                    command=self.decrypt_file, state=tk.DISABLED)
        self.decrypt_btn.pack(side=tk.LEFT, padx=5)
        
        # Status and override section
        status_frame = ttk.Frame(control_frame)
        status_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(status_frame, text="Detection issues? Manual override:").pack(side=tk.LEFT)
        
        self.mark_original_btn = ttk.Button(status_frame, text="Mark as Original",
                                          command=self.mark_as_original, state=tk.DISABLED)
        self.mark_original_btn.pack(side=tk.LEFT, padx=5)
        
        self.mark_encrypted_btn = ttk.Button(status_frame, text="Mark as Encrypted",
                                           command=self.mark_as_encrypted, state=tk.DISABLED)
        self.mark_encrypted_btn.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.encryption_status_label = ttk.Label(control_frame, text="No image loaded",
                                               foreground="gray")
        self.encryption_status_label.pack(pady=5)
        
        # Help text
        ttk.Label(control_frame, text="Note: Higher rounds = stronger encryption but slower processing",
                 foreground="gray").pack(pady=5)
        
    def update_rounds_label(self, *args):
        rounds = int(self.rounds_var.get())
        self.current_rounds_label.config(text=f"Current: {rounds} round{'s' if rounds != 1 else ''}")
    
    def resize_image_for_display(self, img):
        """Resize image to fit display area while maintaining aspect ratio"""
        # Set maximum display dimensions
        max_width = 600   # Increased from 400
        max_height = 400  # Increased from 300
        
        # Get original dimensions
        width, height = img.size
        
        # Calculate scaling factors
        width_factor = max_width / width if width > max_width else 1
        height_factor = max_height / height if height > max_height else 1
        
        # Use the smaller scaling factor to ensure image fits in both dimensions
        scale_factor = min(width_factor, height_factor)
        
        if scale_factor < 1:
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            return img.resize((new_width, new_height), Image.LANCZOS)
        
        return img

    def create_image_display(self, parent):
        self.display_frame = ttk.LabelFrame(parent, text="Image Preview")
        self.display_frame.pack(fill=tk.BOTH, expand=True, padx=5)
        
        # Create containers for original and processed images
        self.original_image_container = ttk.Frame(self.display_frame)
        self.original_image_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.processed_image_container = ttk.Frame(self.display_frame)
        self.processed_image_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Labels for original image
        ttk.Label(self.original_image_container, text="Original Image", font=("Arial", 11, "bold")).pack(pady=(0, 5))
        self.original_image_label = ttk.Label(self.original_image_container, border=1, relief="solid")
        self.original_image_label.pack(fill=tk.BOTH, expand=True)
        self.original_image_info_label = ttk.Label(self.original_image_container, text="No image selected")
        self.original_image_info_label.pack(pady=(5, 0))
        
        # Labels for processed image
        ttk.Label(self.processed_image_container, text="Processed Image", font=("Arial", 11, "bold")).pack(pady=(0, 5))
        self.processed_image_label = ttk.Label(self.processed_image_container, border=1, relief="solid")
        self.processed_image_label.pack(fill=tk.BOTH, expand=True)
        self.processed_image_info_label = ttk.Label(self.processed_image_container, text="No processed image")
        self.processed_image_info_label.pack(pady=(5, 0))
        
        # Keep references to images
        self.original_image = None
        self.processed_image = None
    
    def create_status_bar(self):
        status_frame = ttk.Frame(self.window)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_label = ttk.Label(status_frame, text="Ready", style="Status.TLabel")
        self.status_label.pack(fill=tk.X)
    
    def select_image(self):
        """Select and display an image"""
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp *.tiff"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                # Set the image path first
                self.original_image_path = file_path
                
                # Display the image
                img = Image.open(file_path)
                img = self.resize_image_for_display(img)  # Resize before display
                photo = ImageTk.PhotoImage(img)
                self.original_image_label.configure(image=photo)
                self.original_image_label.image = photo
                
                # Update image info
                size_text = f"Size: {img.width}x{img.height}"
                format_text = f"Format: {img.format if img.format else 'None'}"
                self.original_image_info_label.config(text=f"{size_text} | {format_text}")
                
                # Clear processed image
                self.processed_image_path = None
                self.processed_image_label.configure(image='')
                self.processed_image_info_label.config(text="No processed image")
                
                # Enable both encrypt and decrypt buttons
                self.encrypt_btn.config(state=tk.NORMAL)
                self.decrypt_btn.config(state=tk.NORMAL)
                self.mark_original_btn.config(state=tk.NORMAL)
                self.mark_encrypted_btn.config(state=tk.NORMAL)
                
                # Update status
                self.encryption_status_label.config(text="Image loaded successfully", foreground="black")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {str(e)}")
                self.original_image_path = None
                return

    def encrypt_file(self):
        """Encrypt the selected image"""
        if not self.original_image_path:
            messagebox.showwarning("Warning", "Please select an image first")
            return
            
        try:
            # Get save path
            original_dir = os.path.dirname(self.original_image_path)
            original_name = os.path.splitext(os.path.basename(self.original_image_path))[0]
            save_path = filedialog.asksaveasfilename(
                initialdir=original_dir,
                initialfile=f"{original_name}_encrypted.png",
                defaultextension=".png",
                filetypes=[("PNG files", "*.png"), ("All files", "*.*")]
            )
            
            if not save_path:
                return
                
            # Encrypt and save
            encrypted_img = self.encryptor.encrypt_image(self.original_image_path, save_path)
            
            # Resize and display encrypted image
            encrypted_img = self.resize_image_for_display(encrypted_img)
            photo = ImageTk.PhotoImage(encrypted_img)
            self.processed_image_label.configure(image=photo)
            self.processed_image_label.image = photo
            
            # Update processed image info
            size_text = f"Size: {encrypted_img.width}x{encrypted_img.height}"
            self.processed_image_info_label.config(text=size_text)
            
            # Update UI state
            self.processed_image_path = save_path
            self.encryption_status_label.config(text="Image Encrypted Successfully!", foreground="blue")
            
            # Store last used rounds
            self.last_rounds_label.config(text=f"Last used: {self.rounds_var.get()} round{'s' if self.rounds_var.get() != 1 else ''}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Encryption failed: {str(e)}")

    def decrypt_file(self):
        """Decrypt the selected image"""
        if not self.original_image_path:
            messagebox.showwarning("Warning", "Please select an image first")
            return
            
        try:
            # Get save path
            original_dir = os.path.dirname(self.original_image_path)
            original_name = os.path.splitext(os.path.basename(self.original_image_path))[0]
            if original_name.endswith("_encrypted"):
                original_name = original_name[:-10]
            
            save_path = filedialog.asksaveasfilename(
                initialdir=original_dir,
                initialfile=f"{original_name}_decrypted.png",
                defaultextension=".png",
                filetypes=[("PNG files", "*.png"), ("All files", "*.*")]
            )
            
            if not save_path:
                return
                
            # Decrypt and save
            decrypted_img = self.encryptor.decrypt_image(self.original_image_path, save_path)
            
            # Resize and display decrypted image
            decrypted_img = self.resize_image_for_display(decrypted_img)
            photo = ImageTk.PhotoImage(decrypted_img)
            self.processed_image_label.configure(image=photo)
            self.processed_image_label.image = photo
            
            # Update processed image info
            size_text = f"Size: {decrypted_img.width}x{decrypted_img.height}"
            self.processed_image_info_label.config(text=size_text)
            
            # Update UI state
            self.processed_image_path = save_path
            self.encryption_status_label.config(text="Image Decrypted Successfully!", foreground="green")
            
        except Exception as e:
            messagebox.showerror("Error", f"Decryption failed: {str(e)}")    

    def mark_as_original(self):
        """Manual override to mark the current image as original (unencrypted)"""
        if self.original_image_path:
            self.encryption_status_label.config(text="ORIGINAL IMAGE (Manual Override)", foreground="green")
            self.encrypt_btn.config(state=tk.NORMAL)
            self.decrypt_btn.config(state=tk.DISABLED)
            self.mark_original_btn.config(state=tk.DISABLED)
            self.mark_encrypted_btn.config(state=tk.NORMAL)

    def mark_as_encrypted(self):
        """Manual override to mark the current image as encrypted"""
        if self.original_image_path:
            self.encryption_status_label.config(text="ENCRYPTED IMAGE (Manual Override)", foreground="red")
            self.encrypt_btn.config(state=tk.DISABLED)
            self.decrypt_btn.config(state=tk.NORMAL)
            self.mark_original_btn.config(state=tk.NORMAL)
            self.mark_encrypted_btn.config(state=tk.DISABLED)

    def run(self):
        """Run the main application loop"""
        self.window.mainloop()

# Function to check dependencies and show error if needed
def check_dependencies():
    missing_modules = []
    try:
        import numpy
    except ImportError:
        missing_modules.append("numpy")
        
    try:
        from PIL import Image, ImageTk
    except ImportError:
        missing_modules.append("pillow")
    
    if missing_modules:
        modules_str = ", ".join(missing_modules)
        msg = f"Missing required dependencies: {modules_str}\n\n"
        msg += "Please install the missing packages using pip:\n\n"
        msg += f"pip install {' '.join(missing_modules)}"
        
        root = tk.Tk()
        root.withdraw()  # Hide the root window
        messagebox.showerror("Missing Dependencies", msg)
        return False
    
    return True

# Main entry point
if __name__ == "__main__":
    if check_dependencies():
        try:
            app = ModernGUI()
            app.run()
        except Exception as e:
            root = tk.Tk()
            root.withdraw()  # Hide the root window
            messagebox.showerror("Error", f"An error occurred while starting the application:\n{str(e)}")