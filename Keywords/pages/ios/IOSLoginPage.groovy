package pages.ios

import static com.kms.katalon.core.checkpoint.CheckpointFactory.findCheckpoint
import static com.kms.katalon.core.testcase.TestCaseFactory.findTestCase
import static com.kms.katalon.core.testdata.TestDataFactory.findTestData
import static com.kms.katalon.core.testobject.ObjectRepository.findTestObject
import static com.kms.katalon.core.testobject.ObjectRepository.findWindowsObject

import com.kms.katalon.core.annotation.Keyword
import com.kms.katalon.core.checkpoint.Checkpoint
import com.kms.katalon.core.cucumber.keyword.CucumberBuiltinKeywords as CucumberKW
import com.kms.katalon.core.llm.keyword.LlmKeywords as LLM
import com.kms.katalon.core.mobile.keyword.MobileBuiltInKeywords as Mobile
import com.kms.katalon.core.model.FailureHandling
import com.kms.katalon.core.testcase.TestCase
import com.kms.katalon.core.testdata.TestData
import com.kms.katalon.core.testobject.TestObject
import com.kms.katalon.core.webservice.keyword.WSBuiltInKeywords as WS
import com.kms.katalon.core.webui.keyword.WebUiBuiltInKeywords as WebUI
import com.kms.katalon.core.windows.keyword.WindowsBuiltinKeywords as Windows

import common.PlatformResolver
import contracts.LoginPage
import internal.GlobalVariable

public class IOSLoginPage implements LoginPage {
	
	TestObject txtUsername = PlatformResolver.objectFor('Login', 'inputUsername')
	TestObject txtPassword = PlatformResolver.objectFor('Login', 'inputPassword')
	TestObject btnLogin = PlatformResolver.objectFor('Login', 'buttonLogin')

	@Override
	public void login(String username, String password) {
		Mobile.setText(txtUsername, username, 0)
		Mobile.setText(txtPassword, password, 0)
		Mobile.tap(btnLogin, 0)
	}
	
	@Override
	public boolean isToastMsgDislayed(String expectedMessage) {
		return false // Implement the logic to check for toast message on iOS if applicable
	}
}
