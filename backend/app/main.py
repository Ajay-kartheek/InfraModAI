from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
import logging

from app.config import settings
from app.api.v1.endpoints import auth, analysis, agents, dashboard
from app.core.database import engine, Base

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="InfraModAI API",
    description="Cloud Platform Modernization - Intelligent AI Platform",
    version="1.0.0",
    docs_url="/docs" if settings.environment == "development" else None,
    redoc_url="/redoc" if settings.environment == "development" else None
)

# Add rate limiting middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS - Allow local testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url,
        "http://localhost:3000",
        "http://localhost:8000", 
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
        "null"  # For local HTML files
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(analysis.router, prefix="/api/v1/analyses", tags=["analyses"])
app.include_router(agents.router, prefix="/api/v1/agents", tags=["agents"])
app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["dashboard"])

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}

@app.get("/test-auth", response_class=HTMLResponse)
async def google_auth_demo():
    """
    Google OAuth Authentication Demo Page
    
    This endpoint demonstrates the working Google OAuth integration for the team.
    Shows complete authentication flow with JWT token generation and protected endpoint testing.
    """
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>InfraModAI - Google Sign-In Test</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
        }
        .test-section {
            margin: 20px 0;
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
        .success {
            background-color: #d4edda;
            color: #155724;
            padding: 15px;
            border-radius: 5px;
        }
        .error {
            background-color: #f8d7da;
            color: #721c24;
            padding: 15px;
            border-radius: 5px;
        }
        .info {
            background-color: #d1ecf1;
            color: #0c5460;
            padding: 15px;
            border-radius: 5px;
        }
        pre {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
        }
        #buttonDiv {
            text-align: center;
            margin: 20px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔐 InfraModAI Authentication System Demo</h1>
        
        <div class="info">
            <strong>✅ Production-Ready Google OAuth Integration</strong>
            <p>This demo shows the complete authentication system with real Google OAuth, JWT tokens, and protected endpoints.</p>
            <ul>
                <li>✅ Google OAuth 2.0 integration</li>
                <li>✅ JWT access & refresh tokens</li>
                <li>✅ Role-based access control</li>
                <li>✅ Protected API endpoints</li>
                <li>✅ User session management</li>
            </ul>
        </div>

        <div class="test-section">
            <h3>🚀 Google Sign-In Button</h3>
            <div id="buttonDiv"></div>
        </div>

        <div class="test-section">
            <h3>📊 Authentication Results</h3>
            <div id="results">
                <div class="info">Click "Sign in with Google" to test authentication</div>
            </div>
        </div>

        <div class="test-section">
            <h3>🔍 Debug Information</h3>
            <div id="debug">
                <p><strong>Current Origin:</strong> <span id="currentOrigin"></span></p>
                <p><strong>Backend URL:</strong> http://localhost:8000</p>
                <p><strong>Client ID:</strong> 526673571476-q9ddje5pe476nufrm4sblgetibdunilj5.apps.googleusercontent.com</p>
                <p><strong>OAuth App Status:</strong> Testing mode (allows any user for basic scopes)</p>
                <p><strong>Scopes:</strong> Basic user info (email, profile, openid)</p>
            </div>
        </div>

        <div class="test-section">
            <h3>ℹ️ OAuth Configuration</h3>
            <div class="info">
                <p><strong>Status:</strong> Working as intended - Google allows any user to authenticate when requesting only basic scopes (email, profile).</p>
                <p><strong>Security:</strong> This is Google's standard behavior for basic user information access.</p>
            </div>
        </div>
    </div>

    <!-- Google Sign-In Script -->
    <script src="https://accounts.google.com/gsi/client" async defer></script>

    <script>
        // Show current origin
        document.getElementById('currentOrigin').textContent = window.location.origin;

        function handleCredentialResponse(response) {
            console.log("Encoded JWT ID token: " + response.credential);
            
            // Show loading state
            document.getElementById('results').innerHTML = `
                <div class="info">🔄 Authenticating with backend...</div>
            `;

            // Send the ID token to your backend
            fetch('/api/v1/auth/google/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    id_token: response.credential
                })
            })
            .then(response => {
                if (!response.ok) {
                    return response.text().then(text => {
                        throw new Error(`HTTP ${response.status}: ${text}`);
                    });
                }
                return response.json();
            })
            .then(data => {
                console.log('✅ Login successful:', data);
                
                // Display success results
                document.getElementById('results').innerHTML = `
                    <div class="success">
                        <h4>✅ Authentication Successful!</h4>
                        <p><strong>User:</strong> ${data.user.name} (${data.user.email})</p>
                        <p><strong>Role:</strong> ${data.user.role}</p>
                        <p><strong>Access Token:</strong> ${data.access_token.substring(0, 50)}...</p>
                        <p><strong>Expires In:</strong> ${data.expires_in} seconds</p>
                    </div>
                    <div style="margin-top: 15px;">
                        <button onclick="testProtectedEndpoint('${data.access_token}')">
                            🔒 Test Protected Endpoint
                        </button>
                    </div>
                `;
                
                // Store the access token
                localStorage.setItem('access_token', data.access_token);
            })
            .catch(error => {
                console.error('❌ Login failed:', error);
                
                document.getElementById('results').innerHTML = `
                    <div class="error">
                        <h4>❌ Authentication Failed</h4>
                        <p><strong>Error:</strong> ${error.message}</p>
                    </div>
                `;
            });
        }

        function testProtectedEndpoint(accessToken) {
            document.getElementById('results').innerHTML += `
                <div class="info" style="margin-top: 15px;">🔄 Testing protected endpoint /auth/me...</div>
            `;

            fetch('/api/v1/auth/me', {
                method: 'GET',
                headers: {
                    'Authorization': `Bearer ${accessToken}`,
                    'Content-Type': 'application/json',
                }
            })
            .then(response => {
                if (!response.ok) {
                    return response.text().then(text => {
                        throw new Error(`HTTP ${response.status}: ${text}`);
                    });
                }
                return response.json();
            })
            .then(data => {
                document.getElementById('results').innerHTML += `
                    <div class="success" style="margin-top: 15px;">
                        <h4>✅ Protected Endpoint Success!</h4>
                        <p>Successfully accessed /auth/me endpoint</p>
                        <pre>${JSON.stringify(data, null, 2)}</pre>
                    </div>
                `;
            })
            .catch(error => {
                document.getElementById('results').innerHTML += `
                    <div class="error" style="margin-top: 15px;">
                        <h4>❌ Protected Endpoint Failed</h4>
                        <p>${error.message}</p>
                    </div>
                `;
            });
        }

        window.onload = function () {
            google.accounts.id.initialize({
                client_id: "526673571476-q9ddje5pe476nufrm4sblgtibdunilj5.apps.googleusercontent.com",
                callback: handleCredentialResponse
            });
            
            google.accounts.id.renderButton(
                document.getElementById("buttonDiv"),
                { 
                    theme: "outline", 
                    size: "large",
                    text: "sign_in_with",
                    width: 250
                }
            );
        }
    </script>
</body>
</html>
    """
    return html_content

@app.on_event("startup")
async def startup_event():
    logger.info("InfraModAI API starting up...")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("InfraModAI API shutting down...")