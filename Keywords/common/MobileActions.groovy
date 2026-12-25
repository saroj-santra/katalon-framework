package common

import com.kms.katalon.core.mobile.keyword.MobileBuiltInKeywords as Mobile
import com.kms.katalon.core.model.FailureHandling
import com.kms.katalon.core.testobject.ConditionType
import com.kms.katalon.core.testobject.TestObject

class MobileActions {


    static void setSliderValue(TestObject slider, int targetAmount) {
		int startX = Mobile.getElementLeftPosition(slider, 10)
		int startY = Mobile.getElementTopPosition(slider, 10)
		int width = Mobile.getElementWidth(slider, 10)
		int height = Mobile.getElementHeight(slider, 10)
		// 4. Calculate the vertical center of the slider and target X coordinate
		int centerY = startY + (height / 2) + height*2
		int endX = (int) (startX + (width * (targetAmount / 100.0)))
		
		// 5. Perform the swipe from the left edge of the slider to the target position
		Mobile.swipe(startX, centerY, endX, centerY)
    }

    /**
     * Enter text into a test object input field.
     * @param input the input TestObject
     * @param value the text value to set
     */
    static void enterText(TestObject input, String value) {
        Mobile.setText(input, value, 10)
    }

    /**
     * Tap an element specified by test object.
     * @param element the TestObject to tap
     */
    static void tap(TestObject element) {
		int topLeft = Mobile.getElementLeftPosition(element, 10)
		int topRight = Mobile.getElementTopPosition(element, 10)
		int width = Mobile.getElementWidth(element, 10)
		int height = Mobile.getElementHeight(element, 10)
		int centerX = topLeft + (width / 2)
		int centerY = topRight + (height / 2)		
        Mobile.tapAtPosition(centerX, centerY + height)
    }

    /**
     * Check if a test object (e.g., button) is enabled.
     * @param element the TestObject
     * @return true if enabled
     */
    static boolean isEnabled(TestObject element) {
        return Mobile.getAttribute(element, 'enabled', 10)?.toBoolean() ?: false
    }

    /**
     * Check if a test object (e.g., button) is disabled.
     * @param element the TestObject
     * @return true if disabled
     */
    static boolean isDisabled(TestObject element) {
        return !isEnabled(element)
    }
	
	static String getText(TestObject element) {
		return Mobile.getText(element, 0)
	}
	
	static boolean isToastMessageDisplayed(String expectedMessage) {
		TestObject toastMessage = new TestObject('toastMessage')
		toastMessage.addProperty('xpath', ConditionType.EQUALS, "//android.widget.Toast[@text='${expectedMessage}']")
		return Mobile.verifyElementExist(toastMessage, 10, FailureHandling.OPTIONAL)
	}	
	
}
