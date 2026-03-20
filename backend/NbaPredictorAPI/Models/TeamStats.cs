namespace NbaPredictorAPI.Models;

public class TeamStats
{
    public double RollPts { get; set; }
    public double RollFgPct { get; set; }
    public double RollFg3Pct { get; set; }
    public double RollReb { get; set; }
    public double RollAst { get; set; }
    public double RollTov { get; set; }
    public double RollWin { get; set; }
}

public class PredictionRequest
{
    public required string HomeTeam { get; set; }
    public required string AwayTeam { get; set; }
    public required TeamStats HomeTeamStats { get; set; }
    public required TeamStats AwayTeamStats { get; set; }
    public int RestDaysHome { get; set; } = 2;
    public int RestDaysAway { get; set; } = 2;
    public string? GameDate { get; set; }
}

public class PredictionResult
{
    public required string HomeTeam { get; set; }
    public required string AwayTeam { get; set; }
    public double HomeWinProbability { get; set; }
    public double AwayWinProbability { get; set; }
    public required string PredictedWinner { get; set; }
    public string? GameDate { get; set; }
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;
}

public class ModelMetadata
{
    public required string Season { get; set; }
    public int NGames { get; set; }
    public double CvAccuracyMean { get; set; }
    public double CvAccuracyStd { get; set; }
    public double TrainAccuracy { get; set; }
    public double Auc { get; set; }
    public List<FeatureImportance> TopFeatures { get; set; } = new();
}

public class FeatureImportance
{
    public required string Name { get; set; }
    public double Importance { get; set; }
}
