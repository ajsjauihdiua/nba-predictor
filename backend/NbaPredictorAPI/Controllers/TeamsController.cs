using Microsoft.AspNetCore.Mvc;
using NbaPredictorAPI.Models;
using NbaPredictorAPI.Services;

namespace NbaPredictorAPI.Controllers;

[ApiController]
[Route("api/[controller]")]
public class TeamsController : ControllerBase
{
    private readonly IHttpClientFactory _http;
    private readonly IConfiguration _config;

    public TeamsController(IHttpClientFactory http, IConfiguration config)
    {
        _http = http;
        _config = config;
    }

    private string MlBase => _config["MlService:BaseUrl"] ?? "http://localhost:5050";

    /// <summary>Get all NBA teams with season stats.</summary>
    [HttpGet]
    public async Task<ActionResult> GetAll()
    {
        var client = _http.CreateClient();
        var res = await client.GetAsync($"{MlBase}/teams/standings?conference=all");
        var body = await res.Content.ReadAsStringAsync();
        return Content(body, "application/json");
    }

    /// <summary>Get teams sorted by win rate (standings). conference = all | East | West</summary>
    [HttpGet("standings/{conference}")]
    public async Task<ActionResult> Standings(string conference)
    {
        var client = _http.CreateClient();
        var res = await client.GetAsync($"{MlBase}/teams/standings?conference={conference}");
        var body = await res.Content.ReadAsStringAsync();
        return Content(body, "application/json");
    }

    /// <summary>Get a specific team by abbreviation (e.g. BOS, LAL).</summary>
    [HttpGet("{abbreviation}")]
    public async Task<ActionResult> Get(string abbreviation)
    {
        var client = _http.CreateClient();
        var res = await client.GetAsync($"{MlBase}/teams/standings?conference=all");
        if (!res.IsSuccessStatusCode) return NotFound();

        var teams = await res.Content.ReadFromJsonAsync<List<NbaTeam>>();
        var team = teams?.FirstOrDefault(t =>
            t.Abbreviation.Equals(abbreviation, StringComparison.OrdinalIgnoreCase));
        return team is null ? NotFound() : Ok(team);
    }
}
