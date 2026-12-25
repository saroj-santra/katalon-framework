# Author: your.email@your.domain.com
# Keywords Summary :
# Feature: List of scenarios.
# Scenario: Business rule through list of steps with arguments.
# Given: Some precondition step
# When: Some key actions
# Then: To observe outcomes or validation
# And,But: To enumerate more Given,When,Then steps
# Scenario Outline: List of steps for data-driven as an Examples and <placeholder>
# Examples: Container for s table
# Background: List of steps run before each of the scenarios
# """ (Doc Strings)
# | (Data Tables)
# @ (Tags/Labels):To group Scenarios
# <> (placeholder)
# ""
# # (Comments)
# Sample Feature Definition Template
@mobile @authentication
Feature: Customer authentication for mobile application
  As a banking customer
  I want to be able to login to my account
  So that I can access my account information and perform banking transactions

  @Catalog:Data-Files/CatalogData @UserType:valid_user @ScenarioData:Data-Files/ScenarioData
  Scenario: Successful login
    Given I navigate to the login page
    When I login
    Then I should see the banner message
# 
  @Catalog:Data-Files/CatalogData @UserType:invalid_user @ScenarioData:Data-Files/ScenarioData
  Scenario: Unauthorized login
    Given I navigate to the login page
    When I login
    Then I should see the error alert
