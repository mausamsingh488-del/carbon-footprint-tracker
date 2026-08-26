from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (
    StringField, PasswordField, BooleanField, SubmitField, TextAreaField,
    SelectField, FloatField, DateField, IntegerField, HiddenField
)
from wtforms.validators import (
    DataRequired, Email, EqualTo, Length, NumberRange, Optional, ValidationError
)

from models import User, CATEGORY_CHOICES


class RegisterForm(FlaskForm):
    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=150)])
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=8, message="Password must be at least 8 characters long."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm Password", validators=[DataRequired(), EqualTo("password", message="Passwords must match.")]
    )
    submit = SubmitField("Create Account")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.lower().strip()).first():
            raise ValidationError("An account with this email already exists.")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember Me")
    submit = SubmitField("Log In")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    submit = SubmitField("Send Reset Link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm New Password", validators=[DataRequired(), EqualTo("password", message="Passwords must match.")]
    )
    submit = SubmitField("Reset Password")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current Password", validators=[DataRequired()])
    new_password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm New Password", validators=[DataRequired(), EqualTo("new_password", message="Passwords must match.")]
    )
    submit = SubmitField("Update Password")


class ProfileForm(FlaskForm):
    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=150)])
    daily_goal_kg = FloatField("Daily CO2 Goal (kg)", validators=[DataRequired(), NumberRange(min=0.1, max=1000)])
    avatar = FileField("Profile Picture", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "gif"], "Images only!")])
    submit = SubmitField("Save Changes")


class ActivityForm(FlaskForm):
    category = SelectField("Category", choices=CATEGORY_CHOICES, validators=[DataRequired()])
    description = StringField("Description", validators=[DataRequired(), Length(max=255)])
    quantity = FloatField("Quantity", validators=[DataRequired(), NumberRange(min=0)])
    unit = StringField("Unit (e.g. kWh, km, kg)", validators=[DataRequired(), Length(max=30)])
    date = DateField("Date", validators=[DataRequired()])
    submit = SubmitField("Add Activity")


class GoalForm(FlaskForm):
    title = StringField("Goal Title", validators=[DataRequired(), Length(max=150)])
    target_kg = FloatField("Target CO2 (kg)", validators=[DataRequired(), NumberRange(min=0.1)])
    deadline = DateField("Deadline", validators=[DataRequired()])
    submit = SubmitField("Set Goal")


class CalculatorForm(FlaskForm):
    electricity_kwh = FloatField("Monthly Electricity (kWh)", validators=[Optional(), NumberRange(min=0)], default=0)
    car_km = FloatField("Monthly Car Travel (km)", validators=[Optional(), NumberRange(min=0)], default=0)
    bike_km = FloatField("Monthly Public Transport / Bike (km)", validators=[Optional(), NumberRange(min=0)], default=0)
    flights_hours = FloatField("Monthly Flight Hours", validators=[Optional(), NumberRange(min=0)], default=0)
    diet_type = SelectField(
        "Diet Type",
        choices=[("vegan", "Vegan"), ("vegetarian", "Vegetarian"), ("mixed", "Mixed / Omnivore"), ("heavy_meat", "Heavy Meat")],
        validators=[DataRequired()],
    )
    waste_kg = FloatField("Monthly Household Waste (kg)", validators=[Optional(), NumberRange(min=0)], default=0)
    submit = SubmitField("Calculate My Footprint")


class ContactForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    subject = StringField("Subject", validators=[DataRequired(), Length(max=200)])
    message = TextAreaField("Message", validators=[DataRequired(), Length(min=10, max=2000)])
    submit = SubmitField("Send Message")


class FeedbackForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    rating = SelectField("Rating", choices=[(str(i), f"{i} Star{'s' if i > 1 else ''}") for i in range(5, 0, -1)], validators=[DataRequired()])
    message = TextAreaField("Your Feedback", validators=[DataRequired(), Length(min=5, max=1500)])
    submit = SubmitField("Submit Feedback")


class AdminLoginForm(FlaskForm):
    email = StringField("Admin Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Admin Login")
