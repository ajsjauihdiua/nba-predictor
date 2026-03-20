using NbaPredictorAPI.Models;

namespace NbaPredictorAPI.Services;

public interface ITeamService
{
    List<NbaTeam> GetAllTeams();
    NbaTeam? GetTeam(string abbreviation);
}

public class TeamService : ITeamService
{
    // Static seed data for 2023-24 season (replace with DB in production)
    private static readonly List<NbaTeam> _teams = new()
    {
        new() { Id = 1, Name = "Boston Celtics", Abbreviation = "BOS", Conference = "East", Division = "Atlantic",
                WinRate = 0.695, Wins = 64, Losses = 18, PointsPerGame = 120.6, PointsAllowedPerGame = 108.7, OffensiveRating = 122.1, DefensiveRating = 110.6 },
        new() { Id = 2, Name = "Oklahoma City Thunder", Abbreviation = "OKC", Conference = "West", Division = "Northwest",
                WinRate = 0.659, Wins = 57, Losses = 25, PointsPerGame = 119.6, PointsAllowedPerGame = 111.0, OffensiveRating = 118.9, DefensiveRating = 110.5 },
        new() { Id = 3, Name = "Denver Nuggets", Abbreviation = "DEN", Conference = "West", Division = "Northwest",
                WinRate = 0.622, Wins = 57, Losses = 25, PointsPerGame = 114.8, PointsAllowedPerGame = 110.2, OffensiveRating = 117.9, DefensiveRating = 113.2 },
        new() { Id = 4, Name = "Minnesota Timberwolves", Abbreviation = "MIN", Conference = "West", Division = "Northwest",
                WinRate = 0.598, Wins = 56, Losses = 26, PointsPerGame = 114.5, PointsAllowedPerGame = 109.5, OffensiveRating = 115.7, DefensiveRating = 110.6 },
        new() { Id = 5, Name = "Cleveland Cavaliers", Abbreviation = "CLE", Conference = "East", Division = "Central",
                WinRate = 0.598, Wins = 48, Losses = 34, PointsPerGame = 111.7, PointsAllowedPerGame = 107.3, OffensiveRating = 116.0, DefensiveRating = 111.4 },
        new() { Id = 6, Name = "New York Knicks", Abbreviation = "NYK", Conference = "East", Division = "Atlantic",
                WinRate = 0.573, Wins = 47, Losses = 35, PointsPerGame = 114.8, PointsAllowedPerGame = 111.8, OffensiveRating = 117.2, DefensiveRating = 114.0 },
        new() { Id = 7, Name = "Indiana Pacers", Abbreviation = "IND", Conference = "East", Division = "Central",
                WinRate = 0.561, Wins = 47, Losses = 35, PointsPerGame = 123.3, PointsAllowedPerGame = 121.1, OffensiveRating = 121.0, DefensiveRating = 118.7 },
        new() { Id = 8, Name = "Miami Heat", Abbreviation = "MIA", Conference = "East", Division = "Southeast",
                WinRate = 0.537, Wins = 46, Losses = 36, PointsPerGame = 110.6, PointsAllowedPerGame = 110.9, OffensiveRating = 113.2, DefensiveRating = 113.5 },
        new() { Id = 9, Name = "Los Angeles Lakers", Abbreviation = "LAL", Conference = "West", Division = "Pacific",
                WinRate = 0.524, Wins = 47, Losses = 35, PointsPerGame = 114.3, PointsAllowedPerGame = 113.1, OffensiveRating = 115.0, DefensiveRating = 114.5 },
        new() { Id = 10, Name = "Golden State Warriors", Abbreviation = "GSW", Conference = "West", Division = "Pacific",
                WinRate = 0.500, Wins = 46, Losses = 36, PointsPerGame = 118.7, PointsAllowedPerGame = 118.4, OffensiveRating = 118.0, DefensiveRating = 117.7 },
    };

    public List<NbaTeam> GetAllTeams() => _teams;

    public NbaTeam? GetTeam(string abbreviation) =>
        _teams.FirstOrDefault(t => t.Abbreviation.Equals(abbreviation, StringComparison.OrdinalIgnoreCase));
}
