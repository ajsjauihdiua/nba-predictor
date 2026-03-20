using Microsoft.AspNetCore.Mvc;
using NbaPredictorAPI.Models;
using NbaPredictorAPI.Services;

namespace NbaPredictorAPI.Controllers;

[ApiController]
[Route("api/[controller]")]
public class PredictionsController : ControllerBase
{
    private readonly IMlService _ml;
    private readonly ILogger<PredictionsController> _logger;

    public PredictionsController(IMlService ml, ILogger<PredictionsController> logger)
    {
        _ml = ml;
        _logger = logger;
    }

    /// <summary>Predict win probability for a single game.</summary>
    [HttpPost]
    public async Task<ActionResult<PredictionResult>> Predict([FromBody] PredictionRequest request)
    {
        try
        {
            var result = await _ml.PredictAsync(request);
            return Ok(result);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Prediction failed");
            return StatusCode(503, new { error = "ML service unavailable. Make sure python api.py is running." });
        }
    }

    /// <summary>Predict win probabilities for multiple games.</summary>
    [HttpPost("batch")]
    public async Task<ActionResult<List<PredictionResult>>> PredictBatch([FromBody] List<PredictionRequest> requests)
    {
        try
        {
            var results = await _ml.PredictBatchAsync(requests);
            return Ok(results);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Batch prediction failed");
            return StatusCode(503, new { error = "ML service unavailable." });
        }
    }

    /// <summary>Sample prediction using today's top matchup.</summary>
    [HttpGet("sample")]
    public async Task<ActionResult<PredictionResult>> Sample()
    {
        var request = new PredictionRequest
        {
            HomeTeam = "BOS",
            AwayTeam = "LAL",
            RestDaysHome = 2,
            RestDaysAway = 1,
            GameDate = DateTime.UtcNow.ToString("yyyy-MM-dd"),
            HomeTeamStats = new TeamStats
            {
                RollPts = 120.6, RollFgPct = 0.487, RollFg3Pct = 0.378,
                RollReb = 46.2, RollAst = 27.1, RollTov = 13.2, RollWin = 0.70
            },
            AwayTeamStats = new TeamStats
            {
                RollPts = 114.3, RollFgPct = 0.471, RollFg3Pct = 0.356,
                RollReb = 44.1, RollAst = 25.8, RollTov = 14.1, RollWin = 0.52
            }
        };

        return await Predict(request);
    }
}
