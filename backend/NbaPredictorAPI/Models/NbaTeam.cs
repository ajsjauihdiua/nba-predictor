namespace NbaPredictorAPI.Models;

public class NbaTeam
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public required string Abbreviation { get; set; }
    public required string Conference { get; set; }
    public required string Division { get; set; }
    public string? LogoUrl { get; set; }

    // Current season stats
    public double WinRate { get; set; }
    public int Wins { get; set; }
    public int Losses { get; set; }
    public double PointsPerGame { get; set; }
    public double PointsAllowedPerGame { get; set; }
    public double OffensiveRating { get; set; }
    public double DefensiveRating { get; set; }
}
