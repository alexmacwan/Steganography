import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
import numpy as np

class SteganographyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Steganography Tool")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f0f0")
        
        # Variables
        self.cover_image_path = ""
        self.output_image_path = ""
        self.message = ""
        self.password = ""
        
        # Create Main Frame
        self.main_frame = ttk.Frame(root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Create Notebook for tabs
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Create tabs
        self.encode_tab = ttk.Frame(self.notebook)
        self.decode_tab = ttk.Frame(self.notebook)
        self.about_tab = ttk.Frame(self.notebook)
        
        self.notebook.add(self.encode_tab, text="Encode")
        self.notebook.add(self.decode_tab, text="Decode")
        self.notebook.add(self.about_tab, text="About")
        
        # Setup the encode tab
        self.setup_encode_tab()
        
        # Setup the decode tab
        self.setup_decode_tab()
        
        # Setup the about tab
        self.setup_about_tab()
    
    def setup_encode_tab(self):
        # Left side - Image selection and preview
        left_frame = ttk.Frame(self.encode_tab)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Image selection
        ttk.Label(left_frame, text="Cover Image:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        img_frame = ttk.Frame(left_frame)
        img_frame.grid(row=1, column=0, sticky=tk.NSEW)
        
        self.encode_image_preview = ttk.Label(img_frame, text="No image selected")
        self.encode_image_preview.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Buttons
        btn_frame = ttk.Frame(left_frame)
        btn_frame.grid(row=2, column=0, sticky=tk.EW, pady=10)
        
        ttk.Button(btn_frame, text="Select Image", command=self.select_cover_image).pack(side=tk.LEFT, padx=5)
        
        # Right side - Input forms
        right_frame = ttk.Frame(self.encode_tab)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Message input
        ttk.Label(right_frame, text="Message:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.message_text = tk.Text(right_frame, height=8)
        self.message_text.grid(row=1, column=0, sticky=tk.NSEW, pady=5)
        
        # Password input
        ttk.Label(right_frame, text="Password (optional):").grid(row=2, column=0, sticky=tk.W, pady=5)
        
        self.encode_password_entry = ttk.Entry(right_frame, show="*")
        self.encode_password_entry.grid(row=3, column=0, sticky=tk.EW, pady=5)
        
        # Output path
        ttk.Label(right_frame, text="Output File:").grid(row=4, column=0, sticky=tk.W, pady=5)
        
        output_frame = ttk.Frame(right_frame)
        output_frame.grid(row=5, column=0, sticky=tk.EW, pady=5)
        
        self.output_path_var = tk.StringVar()
        ttk.Entry(output_frame, textvariable=self.output_path_var, state="readonly").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(output_frame, text="Browse", command=self.select_output_path).pack(side=tk.RIGHT)
        
        # Encode button
        ttk.Button(right_frame, text="Encode Message", command=self.encode_message).grid(row=6, column=0, sticky=tk.EW, pady=20)
        
        # Make the text area and image preview expandable
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(1, weight=1)
        left_frame.columnconfigure(0, weight=1)
        left_frame.rowconfigure(1, weight=1)
    
    def setup_decode_tab(self):
        # Main frame
        main_frame = ttk.Frame(self.decode_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Image selection
        ttk.Label(main_frame, text="Stego Image:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        img_frame = ttk.Frame(main_frame)
        img_frame.grid(row=1, column=0, columnspan=2, sticky=tk.NSEW, pady=5)
        
        self.decode_image_preview = ttk.Label(img_frame, text="No image selected")
        self.decode_image_preview.pack(fill=tk.BOTH, expand=True)
        
        # Image selection button
        ttk.Button(main_frame, text="Select Image", command=self.select_stego_image).grid(row=2, column=0, sticky=tk.W, pady=10)
        
        # Password input
        ttk.Label(main_frame, text="Password (if needed):").grid(row=3, column=0, sticky=tk.W, pady=5)
        
        self.decode_password_entry = ttk.Entry(main_frame, show="*")
        self.decode_password_entry.grid(row=3, column=1, sticky=tk.EW, pady=5)
        
        # Decode button
        ttk.Button(main_frame, text="Decode Message", command=self.decode_message).grid(row=4, column=0, columnspan=2, sticky=tk.EW, pady=10)
        
        # Message output
        ttk.Label(main_frame, text="Decoded Message:").grid(row=5, column=0, sticky=tk.W, pady=5)
        
        self.decoded_message_text = tk.Text(main_frame, height=8)
        self.decoded_message_text.grid(row=6, column=0, columnspan=2, sticky=tk.NSEW, pady=5)
        
        # Make the text area and image preview expandable
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        main_frame.rowconfigure(6, weight=1)
    
    def setup_about_tab(self):
        about_frame = ttk.Frame(self.about_tab)
        about_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        about_text = """
        Steganography Tool
        
        This application allows you to hide secret messages within image files using 
        steganography techniques. The LSB (Least Significant Bit) method is used to 
        embed your message into the pixels of the image.
        
        Features:
        - Hide text messages in images
        - Password protection for your hidden messages
        - Extract hidden messages from stego images
        
        How to use:
        1. Encode: Select a cover image, enter your message, and click "Encode Message"
        2. Decode: Select a stego image, enter the password if needed, and click "Decode Message"
        
        Note: The modified image will look identical to the original, but contains your hidden message!
        """
        
        about_label = ttk.Label(about_frame, text=about_text, wraplength=600, justify=tk.LEFT)
        about_label.pack(fill=tk.BOTH, expand=True)
    
    def select_cover_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp")]
        )
        if file_path:
            self.cover_image_path = file_path
            self.display_image(self.encode_image_preview, file_path)
            
            # Set default output path
            dir_name = os.path.dirname(file_path)
            base_name = os.path.basename(file_path)
            name, ext = os.path.splitext(base_name)
            self.output_path_var.set(os.path.join(dir_name, f"{name}_stego.png"))
    
    def select_stego_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp")]
        )
        if file_path:
            self.stego_image_path = file_path
            self.display_image(self.decode_image_preview, file_path)
    
    def select_output_path(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png")]
        )
        if file_path:
            self.output_path_var.set(file_path)
    
    def display_image(self, label, image_path):
        try:
            image = Image.open(image_path)
            width, height = image.size
            
            # Resize for preview if needed
            max_size = 300
            if width > max_size or height > max_size:
                ratio = min(max_size / width, max_size / height)
                width = int(width * ratio)
                height = int(height * ratio)
                image = image.resize((width, height), Image.LANCZOS)
            
            photo = ImageTk.PhotoImage(image)
            label.config(image=photo)
            label.image = photo  # Keep a reference
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image: {str(e)}")
    
    def encode_message(self):
        # Get user inputs
        if not self.cover_image_path:
            messagebox.showerror("Error", "Please select a cover image")
            return
        
        message = self.message_text.get("1.0", tk.END).strip()
        if not message:
            messagebox.showerror("Error", "Please enter a message to hide")
            return
        
        output_path = self.output_path_var.get()
        if not output_path:
            messagebox.showerror("Error", "Please specify an output file path")
            return
        
        password = self.encode_password_entry.get()
        
        try:
            # Implement LSB steganography
            self.lsb_encode(self.cover_image_path, output_path, message, password)
            messagebox.showinfo("Success", "Message successfully hidden in the image!")
        except Exception as e:
            messagebox.showerror("Error", f"Encoding failed: {str(e)}")
    
    def decode_message(self):
        if not hasattr(self, 'stego_image_path'):
            messagebox.showerror("Error", "Please select an image to decode")
            return
        
        password = self.decode_password_entry.get()
        
        try:
            message = self.lsb_decode(self.stego_image_path, password)
            self.decoded_message_text.delete("1.0", tk.END)
            self.decoded_message_text.insert("1.0", message)
        except Exception as e:
            messagebox.showerror("Error", f"Decoding failed: {str(e)}")
    
    def lsb_encode(self, cover_path, output_path, message, password=""):
        """Encode a message into an image using LSB steganography"""
        # Simple encryption if password provided
        if password:
            message = self.simple_encrypt(message, password)
        
        # Convert message to binary
        binary_message = ''.join(format(ord(char), '08b') for char in message)
        binary_message += '00000000'  # End marker
        
        # Open the image
        image = Image.open(cover_path)
        width, height = image.size
        img_array = np.array(image)
        
        # Check if image can hold the message
        max_bytes = (width * height * 3) // 8
        if len(binary_message) > max_bytes * 8:
            raise ValueError(f"Message too large. Max {max_bytes} bytes, but message is {len(binary_message)//8} bytes")
        
        # Flatten the array for easier processing
        flat_img = img_array.flatten()
        
        # Encode message
        idx = 0
        for i in range(len(binary_message)):
            # Get the bit to hide
            bit = int(binary_message[i])
            
            # Modify the LSB of the pixel value
            byte = flat_img[idx]
            flat_img[idx] = (byte & 0xFE) | bit
            
            idx += 1
        
        # Reshape back to original dimensions
        stego_img = flat_img.reshape(img_array.shape)
        
        # Save the modified image
        result_img = Image.fromarray(stego_img.astype(np.uint8))
        result_img.save(output_path, format='PNG')
    
    def lsb_decode(self, stego_path, password=""):
        """Decode a message from an image using LSB steganography"""
        # Open the stego image
        stego_img = Image.open(stego_path)
        img_array = np.array(stego_img)
        
        # Flatten the array
        flat_img = img_array.flatten()
        
        # Extract LSBs to get the hidden message
        binary_message = ""
        byte = ""
        
        for i in range(len(flat_img)):
            # Get LSB
            bit = flat_img[i] & 1
            byte += str(bit)
            
            # Process completed byte
            if len(byte) == 8:
                # Check for terminator
                if byte == '00000000':
                    break
                
                binary_message += byte
                byte = ""
                
                # Check for reasonable message length to avoid infinite loops
                if len(binary_message) > 10000 * 8:  # Cap at ~10KB
                    break
        
        # Convert binary to text
        message = ""
        for i in range(0, len(binary_message), 8):
            if i + 8 <= len(binary_message):
                byte = binary_message[i:i+8]
                message += chr(int(byte, 2))
        
        # Decrypt if password provided
        if password:
            message = self.simple_decrypt(message, password)
        
        return message
    
    def simple_encrypt(self, text, password):
        """Simple XOR encryption - for demonstration only"""
        key = sum(ord(c) for c in password)
        encrypted = ""
        for char in text:
            encrypted += chr(ord(char) ^ (key % 255))
        return encrypted
    
    def simple_decrypt(self, text, password):
        """Simple XOR decryption - for demonstration only"""
        # XOR is symmetric, so encryption and decryption are the same
        return self.simple_encrypt(text, password)

if __name__ == "__main__":
    root = tk.Tk()
    app = SteganographyApp(root)
    root.mainloop()