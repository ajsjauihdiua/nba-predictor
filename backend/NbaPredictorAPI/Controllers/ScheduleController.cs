using Microsoft.AspNetCore.Mvc;
using System.Text.Json;

namespace NbaPredictorAPI.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ScheduleController : ControllerBase
{
    private readonly HttpClient _http;
    private readonly string _mlBaseUrl;

    public ScheduleController(IHttpClientFactory factory, IConfiguration config)
    {
        _http = factory.CreateClient();
        _mlBaseUrl = config["MlService:BaseUrl"] ?? "http://localhost:5050";
    }

    /// <summary>Get today's NBA schedule with win probability predictions.</summary>
    [HttpGet("today")]
    public async Task<IActionResult> Today()
    {
        try
        {
            var resp = await _http.GetAsync($"{_mlBaseUrl}/schedule/today");
            resp.EnsureSuccessStatusCode();
            var json = await resp.Content.ReadAsStringAsync();
            var data = JsonSerializer.Deserialize<JsonElement>(json);
            return Ok(data);
        }
        catch (Exception ex)
        {
            return StatusCode(503, new { error = "Could not fetch schedule: " + ex.Message });
        }
    }
}
