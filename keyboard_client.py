#!/usr/bin/env python3
"""
Keyboard Client Library
Connect to the keyboard broadcast server and receive keyboard events.
"""

import socket
import json
import threading
from typing import Callable, Optional, List

class KeyboardClient:
    def __init__(self, host='127.0.0.1', port=5555):
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
        self.connected = False
        
        # Callbacks
        self.on_key_press = None
        self.on_key_release = None
        self.on_key_event = None  # Generic event handler
        self.on_connect = None
        self.on_disconnect = None
        
        # Thread for receiving messages
        self.receive_thread = None
    
    def connect(self):
        """Connect to the keyboard broadcast server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            self.running = True
            
            print(f"[CLIENT] Connected to server at {self.host}:{self.port}")
            
            # Start receiving messages
            self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receive_thread.start()
            
            if self.on_connect:
                self.on_connect()
            
            return True
            
        except Exception as e:
            print(f"[CLIENT] Connection failed: {e}")
            self.connected = False
            return False
    
    def _receive_loop(self):
        """Continuously receive messages from server"""
        buffer = ""
        
        while self.running:
            try:
                data = self.socket.recv(4096).decode('utf-8')
                
                if not data:
                    # Connection closed
                    print("[CLIENT] Server disconnected")
                    self.connected = False
                    if self.on_disconnect:
                        self.on_disconnect()
                    break
                
                buffer += data
                
                # Process complete JSON messages (delimited by newlines)
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line.strip():
                        try:
                            message = json.loads(line)
                            self._handle_message(message)
                        except json.JSONDecodeError as e:
                            print(f"[CLIENT] JSON decode error: {e}")
                
            except Exception as e:
                if self.running:
                    print(f"[CLIENT] Receive error: {e}")
                    self.connected = False
                    if self.on_disconnect:
                        self.on_disconnect()
                break
    
    def _handle_message(self, message):
        """Handle received message from server"""
        msg_type = message.get('type')
        
        if msg_type == 'connection':
            print(f"[CLIENT] {message.get('message')}")
            
        elif msg_type == 'key_event':
            action = message.get('action')
            
            # Call generic event handler
            if self.on_key_event:
                self.on_key_event(message)
            
            # Call specific handlers
            if action == 'press' and self.on_key_press:
                self.on_key_press(message)
            elif action == 'release' and self.on_key_release:
                self.on_key_release(message)
    
    def disconnect(self):
        """Disconnect from server"""
        self.running = False
        self.connected = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        print("[CLIENT] Disconnected")
    
    def is_connected(self):
        """Check if connected to server"""
        return self.connected
    
    def wait(self):
        """Wait for the receive thread to finish (blocking)"""
        if self.receive_thread:
            self.receive_thread.join()


class ShortcutHandler:
    """
    Helper class for registering and handling keyboard shortcuts
    """
    def __init__(self, client: KeyboardClient):
        self.client = client
        self.shortcuts = {}  # {frozenset(['KEY_A', 'KEY_LEFTCTRL']): callback}
        
        # Attach to client's event handler
        self.client.on_key_press = self._handle_key_press
    
    def register(self, keys: List[str], callback: Callable):
        """
        Register a shortcut
        
        Args:
            keys: List of key names (e.g., ['KEY_LEFTCTRL', 'KEY_A'])
            callback: Function to call when shortcut is triggered
        """
        key_set = frozenset(keys)
        self.shortcuts[key_set] = callback
        print(f"[SHORTCUT] Registered: {' + '.join(keys)}")
    
    def _handle_key_press(self, event):
        """Check if any registered shortcuts match current pressed keys"""
        pressed_keys = event.get('pressed_keys', [])
        pressed_set = frozenset(pressed_keys)
        
        # Check if this matches any registered shortcut
        if pressed_set in self.shortcuts:
            callback = self.shortcuts[pressed_set]
            try:
                callback(event)
            except Exception as e:
                print(f"[SHORTCUT] Error in callback: {e}")


def example_usage():
    """Example of how to use the client library"""
    
    # Create client
    client = KeyboardClient()
    
    # Define event handlers
    def on_press(event):
        keys = event.get('pressed_keys', [])
        print(f"PRESS: {' + '.join(keys)}")
    
    def on_release(event):
        print(f"RELEASE: {event.get('key')}")
    
    # Attach handlers
    client.on_key_press = on_press
    client.on_key_release = on_release
    
    # Connect and wait
    if client.connect():
        try:
            client.wait()
        except KeyboardInterrupt:
            client.disconnect()


if __name__ == '__main__':
    example_usage()
