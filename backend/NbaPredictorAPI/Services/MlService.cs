using System.Text;
using System.Text.Json;
using NbaPredictorAPI.Models;

namespace NbaPredictorAPI.Services;

public interface IMlService
{
    Task<PredictionResult> PredictAsync(PredictionRequest request);
    Task<List<PredictionResult>> PredictBatchAsync(List<PredictionRequest> requests);
    Task<ModelMetadata> GetMetadataAsync();
    Task<bool> IsHealthyAsync();
}

public class MlService : IMlService
{
    private readonly HttpClient _http;
    private readonly string _mlBaseUrl;
    private readonly ILogger<MlService> _logger;

    public MlService(HttpClient http, IConfiguration config, ILogger<MlService> logger)
    {
        _http = http;
        _mlBaseUrl = config["MlService:BaseUrl"] ?? "http://localhost:5050";
        _logger = logger;
    }

    public async Task<bool> IsHealthyAsync()
    {
        try
        {
            var resp = await _http.GetAsync($"{_mlBaseUrl}/health");
            return resp.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }

    public async Task<ModelMetadata> GetMetadataAsync()
    {
        var resp = await _http.GetAsync($"{_mlBaseUrl}/model/metadata");
        resp.EnsureSuccessStatusCode();
        var json = await resp.Content.ReadAsStringAsync();
        var raw = JsonSerializer.Deserialize<JsonElement>(json);

        return new ModelMetadata
        {
            Season = raw.GetProperty("season").GetString() ?? "",
            NGames = raw.GetProperty("n_games").GetInt32(),
            CvAccuracyMean = raw.GetProperty("cv_accuracy_mean").GetDouble(),
            CvAccuracyStd = raw.GetProperty("cv_accuracy_std").GetDouble(),
            TrainAccuracy = raw.GetProperty("train_accuracy").GetDouble(),
            Auc = raw.GetProperty("auc").GetDouble(),
            TopFeatures = raw.GetProperty("top_features").EnumerateArray()
                .Select(f => new FeatureImportance
                {
                    Name = f.GetProperty("name").GetString() ?? "",
                    Importance = f.GetProperty("importance").GetDouble()
                }).ToList()
        };
    }

    public async Task<PredictionResult> PredictAsync(PredictionRequest request)
    {
        var payload = BuildPayload(request);
        var content = new StringContent(
            JsonSerializer.Serialize(payload),
            Encoding.UTF8,
            "application/json"
        );

        var resp = await _http.PostAsync($"{_mlBaseUrl}/predict", content);
        resp.EnsureSuccessStatusCode();

        var json = await resp.Content.ReadAsStringAsync();
        var raw = JsonSerializer.Deserialize<JsonElement>(json);

        return new PredictionResult
        {
            HomeTeam = request.HomeTeam,
            AwayTeam = request.AwayTeam,
            HomeWinProbability = raw.GetProperty("home_win_probability").GetDouble(),
            AwayWinProbability = raw.GetProperty("away_win_probability").GetDouble(),
            PredictedWinner = raw.GetProperty("predicted_winner").GetString() == "home"
                ? request.HomeTeam
                : request.AwayTeam,
            GameDate = request.GameDate
        };
    }

    public async Task<List<PredictionResult>> PredictBatchAsync(List<PredictionRequest> requests)
    {
        var games = requests.Select((r, i) => new
        {
            game_id = i,
            home_team = r.HomeTeam,
            away_team = r.AwayTeam,
            rest_days_home = r.RestDaysHome,
            rest_days_away = r.RestDaysAway,
            home_team_stats = ToStatDict(r.HomeTeamStats),
            away_team_stats = ToStatDict(r.AwayTeamStats)
        });

        var payload = new { games };
        var content = new StringContent(
            JsonSerializer.Serialize(payload),
            Encoding.UTF8,
            "application/json"
        );

        var resp = await _http.PostAsync($"{_mlBaseUrl}/predict/batch", content);
        resp.EnsureSuccessStatusCode();

        var json = await resp.Content.ReadAsStringAsync();
        var raw = JsonSerializer.Deserialize<JsonElement>(json);

        return raw.GetProperty("predictions").EnumerateArray()
            .Select((p, i) => new PredictionResult
            {
                HomeTeam = p.GetProperty("home_team").GetString() ?? "",
                AwayTeam = p.GetProperty("away_team").GetString() ?? "",
                HomeWinProbability = p.GetProperty("home_win_probability").GetDouble(),
                AwayWinProbability = p.GetProperty("away_win_probability").GetDouble(),
                PredictedWinner = p.GetProperty("predicted_winner").GetString() == "home"
                    ? (p.GetProperty("home_team").GetString() ?? "")
                    : (p.GetProperty("away_team").GetString() ?? ""),
                GameDate = requests[i].GameDate
            }).ToList();
    }

    private static object BuildPayload(PredictionRequest r) => new
    {
        rest_days_home = r.RestDaysHome,
        rest_days_away = r.RestDaysAway,
        home_team_stats = ToStatDict(r.HomeTeamStats),
        away_team_stats = ToStatDict(r.AwayTeamStats)
    };

    private static Dictionary<string, double> ToStatDict(TeamStats s) => new()
    {
        ["ROLL_PTS"] = s.RollPts,
        ["ROLL_FG_PCT"] = s.RollFgPct,
        ["ROLL_FG3_PCT"] = s.RollFg3Pct,
        ["ROLL_REB"] = s.RollReb,
        ["ROLL_AST"] = s.RollAst,
        ["ROLL_TOV"] = s.RollTov,
        ["ROLL_WIN"] = s.RollWin
    };
}
