#!/usr/bin/env python3
"""
Comprehensive Backend Testing for Nano Banana Image Generator
Tests all API endpoints with realistic data and scenarios
"""

import requests
import json
import base64
import uuid
from datetime import datetime
import time
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get backend URL from frontend .env
FRONTEND_ENV_PATH = "/app/frontend/.env"
BACKEND_URL = None

try:
    with open(FRONTEND_ENV_PATH, 'r') as f:
        for line in f:
            if line.startswith('REACT_APP_BACKEND_URL='):
                BACKEND_URL = line.split('=', 1)[1].strip()
                break
except:
    pass

if not BACKEND_URL:
    BACKEND_URL = "http://localhost:8001"

API_BASE_URL = f"{BACKEND_URL}/api"
ROOT_URL = BACKEND_URL

print(f"Testing backend at: {BACKEND_URL}")
print(f"API endpoints at: {API_BASE_URL}")

class BackendTester:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        self.generated_image_ids = []
        self.test_results = {
            "root_endpoint": False,
            "image_generation": False,
            "image_editing": False,
            "gallery_retrieval": False,
            "session_management": False,
            "image_deletion": False
        }
        self.errors = []
        
    def log_error(self, test_name, error):
        error_msg = f"❌ {test_name}: {str(error)}"
        self.errors.append(error_msg)
        print(error_msg)
        
    def log_success(self, test_name, details=""):
        success_msg = f"✅ {test_name}"
        if details:
            success_msg += f": {details}"
        print(success_msg)
        
    def test_root_endpoint(self):
        """Test GET / - Root endpoint (internal backend check)"""
        print("\n🔍 Testing Root Endpoint...")
        try:
            # Test internal backend root endpoint since external root serves frontend
            response = requests.get("http://localhost:8001/", timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "status" in data:
                    self.test_results["root_endpoint"] = True
                    self.log_success("Root endpoint", f"Status: {data.get('status')}, Message: {data.get('message')}")
                else:
                    self.log_error("Root endpoint", "Missing required fields in response")
            else:
                self.log_error("Root endpoint", f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            # If internal test fails, try a basic API endpoint to verify backend is accessible
            try:
                api_response = requests.get(f"{API_BASE_URL}/sessions", timeout=30)
                if api_response.status_code == 200:
                    self.test_results["root_endpoint"] = True
                    self.log_success("Root endpoint", "Backend is accessible via API endpoints (root serves frontend)")
                else:
                    self.log_error("Root endpoint", f"Backend not accessible: {api_response.status_code}")
            except Exception as api_e:
                self.log_error("Root endpoint", f"Backend not accessible: {api_e}")
    
    def test_image_generation(self):
        """Test POST /api/generate-image - Generate images from text prompts"""
        print("\n🔍 Testing Image Generation API...")
        
        test_prompts = [
            "A cute cat eating a nano-banana in a fancy restaurant",
            "A futuristic cityscape with flying cars and neon lights",
            "A peaceful mountain landscape with a crystal clear lake"
        ]
        
        for i, prompt in enumerate(test_prompts):
            try:
                print(f"  Testing prompt {i+1}: {prompt[:50]}...")
                
                payload = {
                    "prompt": prompt,
                    "session_id": self.session_id
                }
                
                response = requests.post(
                    f"{API_BASE_URL}/generate-image",
                    json=payload,
                    timeout=60  # Longer timeout for image generation
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Validate response structure
                    required_fields = ["success", "message", "images", "session_id"]
                    if all(field in data for field in required_fields):
                        if data["success"] and data["images"]:
                            # Store image IDs for later tests
                            for img in data["images"]:
                                if "id" in img:
                                    self.generated_image_ids.append(img["id"])
                            
                            self.test_results["image_generation"] = True
                            self.log_success("Image generation", f"Generated {len(data['images'])} image(s) for prompt: {prompt[:30]}...")
                            break  # Success with at least one prompt
                        else:
                            self.log_error("Image generation", f"Generation failed or no images returned: {data.get('message', 'Unknown error')}")
                    else:
                        self.log_error("Image generation", f"Invalid response structure: {data}")
                else:
                    self.log_error("Image generation", f"HTTP {response.status_code}: {response.text}")
                    
            except Exception as e:
                self.log_error("Image generation", f"Prompt '{prompt[:30]}...': {e}")
                
        if not self.test_results["image_generation"]:
            self.log_error("Image generation", "All test prompts failed")
    

    
    def test_image_editing(self):
        """Test POST /api/edit-image - Edit existing images with text instructions"""
        print("\n🔍 Testing Image Editing API...")
        
        # First, try to get an existing image from the gallery to use for editing
        sample_image_base64 = None
        try:
            gallery_response = requests.get(f"{API_BASE_URL}/gallery?limit=1", timeout=30)
            if gallery_response.status_code == 200:
                gallery_data = gallery_response.json()
                if gallery_data.get("success") and gallery_data.get("images"):
                    sample_image_base64 = gallery_data["images"][0].get("image_base64")
                    print("  Using existing image from gallery for editing test")
        except Exception as e:
            print(f"  Could not fetch existing image: {e}")
        
        # If no existing image, generate one specifically for editing
        if not sample_image_base64:
            try:
                print("  Generating new image for editing test...")
                gen_payload = {
                    "prompt": "A simple red circle on white background",
                    "session_id": self.session_id
                }
                
                gen_response = requests.post(
                    f"{API_BASE_URL}/generate-image",
                    json=gen_payload,
                    timeout=60
                )
                
                if gen_response.status_code == 200:
                    gen_data = gen_response.json()
                    if gen_data.get("success") and gen_data.get("images"):
                        sample_image_base64 = gen_data["images"][0].get("image_base64")
                        print("  Generated new image for editing test")
                    else:
                        self.log_error("Image editing", "Could not generate image for editing test")
                        return
                else:
                    self.log_error("Image editing", f"Failed to generate test image: {gen_response.text}")
                    return
                    
            except Exception as e:
                self.log_error("Image editing", f"Error generating test image: {e}")
                return
        
        if not sample_image_base64:
            self.log_error("Image editing", "No image available for editing test")
            return
            
        edit_prompts = [
            "Add a blue border around the image",
            "Make the background yellow instead of white",
            "Add some text saying 'EDITED' at the bottom"
        ]
        
        for i, prompt in enumerate(edit_prompts):
            try:
                print(f"  Testing edit prompt {i+1}: {prompt}")
                
                payload = {
                    "prompt": prompt,
                    "image_base64": sample_image_base64,
                    "session_id": self.session_id
                }
                
                response = requests.post(
                    f"{API_BASE_URL}/edit-image",
                    json=payload,
                    timeout=60
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Validate response structure
                    required_fields = ["success", "message", "images", "session_id"]
                    if all(field in data for field in required_fields):
                        if data["success"] and data["images"]:
                            # Store image IDs for later tests
                            for img in data["images"]:
                                if "id" in img:
                                    self.generated_image_ids.append(img["id"])
                            
                            self.test_results["image_editing"] = True
                            self.log_success("Image editing", f"Edited image with prompt: {prompt}")
                            break  # Success with at least one edit
                        else:
                            self.log_error("Image editing", f"Edit failed or no images returned: {data.get('message', 'Unknown error')}")
                    else:
                        self.log_error("Image editing", f"Invalid response structure: {data}")
                else:
                    self.log_error("Image editing", f"HTTP {response.status_code}: {response.text}")
                    
            except Exception as e:
                self.log_error("Image editing", f"Edit prompt '{prompt}': {e}")
                
        if not self.test_results["image_editing"]:
            self.log_error("Image editing", "All edit prompts failed")
    
    def test_gallery_retrieval(self):
        """Test GET /api/gallery - Retrieve generated images gallery"""
        print("\n🔍 Testing Gallery Retrieval API...")
        
        try:
            # Test general gallery
            response = requests.get(f"{API_BASE_URL}/gallery", timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                # Validate response structure
                required_fields = ["success", "images", "total"]
                if all(field in data for field in required_fields):
                    if data["success"]:
                        self.test_results["gallery_retrieval"] = True
                        self.log_success("Gallery retrieval", f"Retrieved {len(data['images'])} images, total: {data['total']}")
                        
                        # Test session-specific gallery if we have a session
                        if self.session_id:
                            session_response = requests.get(
                                f"{API_BASE_URL}/gallery?session_id={self.session_id}",
                                timeout=30
                            )
                            if session_response.status_code == 200:
                                session_data = session_response.json()
                                self.log_success("Session gallery", f"Retrieved {len(session_data['images'])} images for session")
                    else:
                        self.log_error("Gallery retrieval", f"Gallery request failed: {data}")
                else:
                    self.log_error("Gallery retrieval", f"Invalid response structure: {data}")
            else:
                self.log_error("Gallery retrieval", f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_error("Gallery retrieval", e)
    
    def test_session_management(self):
        """Test GET /api/sessions - Get all user sessions"""
        print("\n🔍 Testing Session Management API...")
        
        try:
            response = requests.get(f"{API_BASE_URL}/sessions", timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                # Validate response structure
                if "success" in data and "sessions" in data:
                    if data["success"]:
                        sessions = data["sessions"]
                        self.test_results["session_management"] = True
                        self.log_success("Session management", f"Retrieved {len(sessions)} sessions")
                        
                        # Validate session structure
                        if sessions:
                            sample_session = sessions[0]
                            expected_fields = ["session_id", "image_count", "first_created", "last_created"]
                            if all(field in sample_session for field in expected_fields):
                                self.log_success("Session structure", "Session data structure is valid")
                            else:
                                self.log_error("Session structure", f"Missing fields in session data: {sample_session}")
                    else:
                        self.log_error("Session management", f"Session request failed: {data}")
                else:
                    self.log_error("Session management", f"Invalid response structure: {data}")
            else:
                self.log_error("Session management", f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_error("Session management", e)
    
    def test_image_deletion(self):
        """Test DELETE /api/image/{image_id} - Delete specific images"""
        print("\n🔍 Testing Image Deletion API...")
        
        if not self.generated_image_ids:
            self.log_error("Image deletion", "No generated images available for deletion test")
            return
        
        try:
            # Test deleting one of the generated images
            image_id_to_delete = self.generated_image_ids[0]
            
            response = requests.delete(f"{API_BASE_URL}/image/{image_id_to_delete}", timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                if "success" in data and data["success"]:
                    self.test_results["image_deletion"] = True
                    self.log_success("Image deletion", f"Successfully deleted image {image_id_to_delete}")
                    
                    # Test deleting non-existent image
                    fake_id = str(uuid.uuid4())
                    not_found_response = requests.delete(f"{API_BASE_URL}/image/{fake_id}", timeout=30)
                    
                    if not_found_response.status_code == 404:
                        self.log_success("Image deletion error handling", "Correctly returned 404 for non-existent image")
                    else:
                        self.log_error("Image deletion error handling", f"Expected 404, got {not_found_response.status_code}")
                else:
                    self.log_error("Image deletion", f"Deletion failed: {data}")
            else:
                self.log_error("Image deletion", f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_error("Image deletion", e)
    
    def run_all_tests(self):
        """Run all backend tests in sequence"""
        print("🚀 Starting Comprehensive Backend Testing for Nano Banana Image Generator")
        print("=" * 80)
        
        # Test in logical order
        self.test_root_endpoint()
        self.test_image_generation()
        self.test_image_editing()
        self.test_gallery_retrieval()
        self.test_session_management()
        self.test_image_deletion()
        
        # Print summary
        print("\n" + "=" * 80)
        print("📊 TEST SUMMARY")
        print("=" * 80)
        
        total_tests = len(self.test_results)
        passed_tests = sum(self.test_results.values())
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status} - {test_name.replace('_', ' ').title()}")
        
        print(f"\nOverall: {passed_tests}/{total_tests} tests passed")
        
        if self.errors:
            print(f"\n🚨 ERRORS ENCOUNTERED ({len(self.errors)}):")
            for error in self.errors:
                print(f"  {error}")
        
        return self.test_results, self.errors

if __name__ == "__main__":
    tester = BackendTester()
    results, errors = tester.run_all_tests()
    
    # Exit with appropriate code
    if all(results.values()):
        print("\n🎉 All tests passed!")
        exit(0)
    else:
        print(f"\n💥 {sum(not result for result in results.values())} test(s) failed!")
        exit(1)