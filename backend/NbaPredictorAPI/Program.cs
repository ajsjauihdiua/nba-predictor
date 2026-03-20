using NbaPredictorAPI.Services;

var builder = WebApplication.CreateBuilder(args);

// Services
builder.Services.AddControllers();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(c =>
{
    c.SwaggerDoc("v1", new()
    {
        Title = "NBA Predictor API",
        Version = "v1",
        Description = "NBA win/loss prediction powered by XGBoost ML model"
    });
    var xmlFile = $"{System.Reflection.Assembly.GetExecutingAssembly().GetName().Name}.xml";
    var xmlPath = Path.Combine(AppContext.BaseDirectory, xmlFile);
    if (File.Exists(xmlPath)) c.IncludeXmlComments(xmlPath);
});

builder.Services.AddHttpClient<IMlService, MlService>();
builder.Services.AddHttpClient();
builder.Services.AddSingleton<ITeamService, TeamService>();

builder.Services.AddCors(options =>
{
    options.AddDefaultPolicy(policy =>
        policy.AllowAnyOrigin().AllowAnyMethod().AllowAnyHeader());
});

var app = builder.Build();

app.UseSwagger();
app.UseSwaggerUI(c =>
{
    c.SwaggerEndpoint("/swagger/v1/swagger.json", "NBA Predictor API v1");
    c.RoutePrefix = string.Empty; // Swagger at root
});

app.UseCors();
app.UseAuthorization();
app.MapControllers();

app.Run();
