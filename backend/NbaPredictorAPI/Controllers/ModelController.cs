using Microsoft.AspNetCore.Mvc;
using NbaPredictorAPI.Models;
using NbaPredictorAPI.Services;

namespace NbaPredictorAPI.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ModelController : ControllerBase
{
    private readonly IMlService _ml;

    public ModelController(IMlService ml) => _ml = ml;

    /// <summary>Get model metadata: accuracy, AUC, feature importances.</summary>
    [HttpGet("metadata")]
    public async Task<ActionResult<ModelMetadata>> GetMetadata()
    {
        try
        {
            var meta = await _ml.GetMetadataAsync();
            return Ok(meta);
        }
        catch
        {
            return StatusCode(503, new { error = "ML service unavailable." });
        }
    }

    /// <summary>Check if ML service is running.</summary>
    [HttpGet("health")]
    public async Task<IActionResult> Health()
    {
        var ok = await _ml.IsHealthyAsync();
        return ok
            ? Ok(new { status = "ok", mlService = "connected" })
            : StatusCode(503, new { status = "degraded", mlService = "unreachable" });
    }
}
