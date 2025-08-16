class EtsyTrendRadarException(Exception):
    """Base exception for Etsy Trend Radar application"""
    pass


class ScrapingException(EtsyTrendRadarException):
    """Raised when scraping operations fail"""
    pass


class TrendAnalysisException(EtsyTrendRadarException):
    """Raised when trend analysis fails"""
    pass


class EmailServiceException(EtsyTrendRadarException):
    """Raised when email service operations fail"""
    pass


class DatabaseException(EtsyTrendRadarException):
    """Raised when database operations fail"""
    pass


class ConfigurationException(EtsyTrendRadarException):
    """Raised when configuration is invalid"""
    pass


class RateLimitException(ScrapingException):
    """Raised when rate limits are exceeded"""
    pass