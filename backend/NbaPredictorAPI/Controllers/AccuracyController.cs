using Microsoft.AspNetCore.Mvc;
using System.Text.Json;

namespace NbaPredictorAPI.Controllers;

[ApiController]
[Route("api/[controller]")]
public class AccuracyController : ControllerBase
{
    private readonly HttpClient _http;
    private readonly string _mlBaseUrl;

    public AccuracyController(IHttpClientFactory factory, IConfiguration config)
    {
        _http = factory.CreateClient();
        _mlBaseUrl = config["MlService:BaseUrl"] ?? "http://localhost:5050";
    }

    /// <summary>Get prediction accuracy statistics.</summary>
    [HttpGet]
    public async Task<IActionResult> Get()
    {
        try
        {
            var resp = await _http.GetAsync($"{_mlBaseUrl}/accuracy");
            resp.EnsureSuccessStatusCode();
            var json = await resp.Content.ReadAsStringAsync();
            var data = JsonSerializer.Deserialize<JsonElement>(json);
            return Ok(data);
        }
        catch (Exception ex)
        {
            return StatusCode(503, new { error = "Could not fetch accuracy stats: " + ex.Message });
        }
    }
}
