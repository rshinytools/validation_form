from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

def get_custom_swagger_ui_html(
    *,
    openapi_url: str,
    title: str,
) -> HTMLResponse:
    """
    Custom Swagger UI with dark theme support
    """
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{title}</title>
        <meta charset="utf-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link rel="stylesheet" type="text/css" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
        <link rel="stylesheet" type="text/css" href="/static/swagger-dark.css">
        <style>
            body {{
                margin: 0;
                padding: 0;
            }}
            .swagger-ui-dark {{
                min-height: 100vh;
            }}
        </style>
    </head>
    <body class="swagger-ui-dark">
        <div id="swagger-ui"></div>
        <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
        <script>
            const ui = SwaggerUIBundle({{
                url: '{openapi_url}',
                dom_id: '#swagger-ui',
                deepLinking: true,
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIBundle.SwaggerUIStandalonePreset
                ],
                layout: "BaseLayout",
                syntaxHighlight: {{
                    theme: "monokai"
                }},
                displayRequestDuration: true,
                filter: true,
                persistAuthorization: true,
            }})
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)
