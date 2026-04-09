from google import genai

client = genai.Client(api_key="AIzaSyCcDyKEsde1flzr_WxKmLJ_O9QGG7F_WrY")

response = client.responses.generate(
    model="gemini-1.5-flash",
    input="Say hello"
)

print(response.output_text)